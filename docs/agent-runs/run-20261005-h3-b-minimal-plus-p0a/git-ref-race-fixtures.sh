#!/bin/sh
set -eu

root=$(mktemp -d "${TMPDIR:-/tmp}/p0a-git-races.XXXXXX")
trap 'rm -rf "$root"' EXIT HUP INT TERM

init_case() {
    case_name=$1
    with_authority=$2
    case_root="$root/$case_name"
    bare="$case_root/remote.git"
    seed="$case_root/seed"
    mkdir -p "$case_root"
    git init --bare -q "$bare"
    git init -q -b main "$seed"
    git -C "$seed" config user.name 'P0a fixture'
    git -C "$seed" config user.email 'p0a-fixture@example.invalid'
    printf 'root\n' > "$seed/root.txt"
    git -C "$seed" add root.txt
    git -C "$seed" commit -q -m 'fixture root O'
    old=$(git -C "$seed" rev-parse HEAD)
    object_format=$(git -C "$seed" rev-parse --show-object-format)
    if [ "$object_format" = sha256 ]; then zero=$(printf '%064d' 0); else zero=$(printf '%040d' 0); fi
    git -C "$seed" remote add origin "$bare"
    git -C "$seed" push -q origin main
    git --git-dir="$bare" symbolic-ref HEAD refs/heads/main
    if [ "$with_authority" = yes ]; then
        git --git-dir="$bare" update-ref refs/heads/controller/remaining-work/authoritative "$old" "$(printf '%040d' 0)"
    fi
    git clone -q "$bare" "$case_root/a"
    git clone -q "$bare" "$case_root/b"
    for lane in a b; do
        git -C "$case_root/$lane" config user.name "P0a $lane"
        git -C "$case_root/$lane" config user.email "p0a-$lane@example.invalid"
        git -C "$case_root/$lane" merge-base --is-ancestor "$old" HEAD
    done
    printf 'proposal A\n' > "$case_root/a/proposal-a.txt"
    git -C "$case_root/a" add proposal-a.txt
    git -C "$case_root/a" commit -q -m 'proposal A descends from O'
    printf 'proposal B\n' > "$case_root/b/proposal-b.txt"
    git -C "$case_root/b" add proposal-b.txt
    git -C "$case_root/b" commit -q -m 'proposal B descends from O'
    git -C "$case_root/a" push -q origin HEAD:refs/heads/fixture/proposal-a
    git -C "$case_root/b" push -q origin HEAD:refs/heads/fixture/proposal-b
    hook_dir="$bare/hooks"
    barrier="$case_root/barrier"
    mkdir -p "$barrier"
    cat > "$hook_dir/pre-receive" <<HOOK
#!/bin/sh
set -eu
barrier='$barrier'
read old new ref
printf '%s %s %s\n' "\$old" "\$new" "\$ref" > "\$barrier/update.\$PPID"
token=
for n in 1 2; do
    if mkdir "\$barrier/arrived.\$n" 2>/dev/null; then token="\$n"; break; fi
done
test -n "\$token"
while [ ! -d "\$barrier/arrived.1" ] || [ ! -d "\$barrier/arrived.2" ]; do sleep 0.01; done
HOOK
    chmod +x "$hook_dir/pre-receive"
    printf '%s\n' "$old" > "$case_root/old.sha"
    printf '%s\n' "$zero" > "$case_root/zero.sha"
}

run_competing_pushes() {
    case_root=$1
    authority=refs/heads/controller/remaining-work/authoritative
    (if git -C "$case_root/a" push origin "HEAD:$authority" > "$case_root/push-a.log" 2>&1; then status=0; else status=$?; fi; printf '%s\n' "$status" > "$case_root/push-a.status") &
    pid_a=$!
    (if git -C "$case_root/b" push origin "HEAD:$authority" > "$case_root/push-b.log" 2>&1; then status=0; else status=$?; fi; printf '%s\n' "$status" > "$case_root/push-b.status") &
    pid_b=$!
    wait "$pid_a" || :
    wait "$pid_b" || :
    status_a=$(cat "$case_root/push-a.status")
    status_b=$(cat "$case_root/push-b.status")
    expected_old=$(cat "$case_root/old.sha")
    if [ "$case_root" = "$root/absent" ]; then expected_old=$(cat "$case_root/zero.sha"); fi
    update_count=0
    for update in "$case_root"/barrier/update.*; do
        update_count=$((update_count + 1))
        recorded_old=$(awk '{print $1}' "$update")
        test "$recorded_old" = "$expected_old"
    done
    test "$update_count" -eq 2
    if [ "$status_a" -eq 0 ] && [ "$status_b" -ne 0 ]; then
        winner=$(git -C "$case_root/a" rev-parse HEAD)
        loser=$(git -C "$case_root/b" rev-parse HEAD)
    elif [ "$status_b" -eq 0 ] && [ "$status_a" -ne 0 ]; then
        winner=$(git -C "$case_root/b" rev-parse HEAD)
        loser=$(git -C "$case_root/a" rev-parse HEAD)
    else
        cat "$case_root/push-a.log" "$case_root/push-b.log"
        echo "expected exactly one competing push to succeed; statuses=$status_a,$status_b" >&2
        return 1
    fi
    actual=$(git --git-dir="$case_root/remote.git" rev-parse "$authority")
    test "$actual" = "$winner"
    printf 'push A exit=%s; push B exit=%s; authority=%s; winner=%s; loser=%s\n' "$status_a" "$status_b" "$actual" "$winner" "$loser"
    printf 'both receive-pack updates carried exact expected-old OID %s\n' "$expected_old"
    cat "$case_root/push-a.log" "$case_root/push-b.log"
    printf '%s\n' "$winner" > "$case_root/winner.sha"
    printf '%s\n' "$loser" > "$case_root/loser.sha"
}

explicit_expected_old_checks() {
    case_root=$1
    authority_fixture=refs/heads/controller/remaining-work/authoritative-explicit-cas-fixture
    old=$(cat "$case_root/old.sha")
    zero=$(cat "$case_root/zero.sha")
    proposal_a=$(git -C "$case_root/a" rev-parse HEAD)
    proposal_b=$(git -C "$case_root/b" rev-parse HEAD)
    if [ "$case_root" = "$root/existing" ]; then
        git --git-dir="$case_root/remote.git" update-ref "$authority_fixture" "$old" "$zero"
        expected_old=$old
    else
        expected_old=$zero
    fi
    git --git-dir="$case_root/remote.git" update-ref "$authority_fixture" "$proposal_a" "$expected_old"
    if git --git-dir="$case_root/remote.git" update-ref "$authority_fixture" "$proposal_b" "$expected_old" > "$case_root/explicit-stale-cas.log" 2>&1; then
        echo "competing explicit expected-old update unexpectedly succeeded in $case_root" >&2
        exit 1
    fi
    actual=$(git --git-dir="$case_root/remote.git" rev-parse "$authority_fixture")
    test "$actual" = "$proposal_a"
    printf 'git update-ref %s <proposal-B> %s => rejected; winner remains %s\n' "$authority_fixture" "$expected_old" "$actual"
    cat "$case_root/explicit-stale-cas.log"
}

echo 'EXISTING_REF_RACE: both proposals descend from O; both updates enter receive-pack with expected old O.'
init_case existing yes
explicit_expected_old_checks "$root/existing"
run_competing_pushes "$root/existing"
old=$(cat "$root/existing/old.sha")
winner=$(cat "$root/existing/winner.sha")
loser=$(cat "$root/existing/loser.sha")
if git --git-dir="$root/existing/remote.git" update-ref refs/heads/controller/remaining-work/authoritative "$loser" "$old" > "$root/existing/stale-cas.log" 2>&1; then
    echo 'stale expected-old update unexpectedly succeeded' >&2
    exit 1
fi
printf 'stale expected-old update rejected; authority remains %s\n' "$(git --git-dir="$root/existing/remote.git" rev-parse refs/heads/controller/remaining-work/authoritative)"
cat "$root/existing/stale-cas.log"

echo 'ABSENT_REF_INITIALIZATION_RACE: both initializers observe absence and submit competing create-if-absent updates.'
init_case absent no
explicit_expected_old_checks "$root/absent"
run_competing_pushes "$root/absent"
winner=$(cat "$root/absent/winner.sha")
if git --git-dir="$root/absent/remote.git" update-ref refs/heads/controller/remaining-work/authoritative "$winner" "$(printf '%040d' 0)" > "$root/absent/second-create.log" 2>&1; then
    echo 'second expected-absent create unexpectedly succeeded' >&2
    exit 1
fi
printf 'second expected-absent create rejected; authority remains %s\n' "$(git --git-dir="$root/absent/remote.git" rev-parse refs/heads/controller/remaining-work/authoritative)"
cat "$root/absent/second-create.log"
