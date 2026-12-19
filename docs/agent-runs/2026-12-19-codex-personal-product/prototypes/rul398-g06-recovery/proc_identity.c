#include <libproc.h>
#include <sys/proc_info.h>
#include <sys/types.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
int main(int argc, char **argv) {
    if (argc != 2) return 64;
    char *end = NULL;
    long value = strtol(argv[1], &end, 10);
    if (!end || *end || value <= 0) return 64;
    pid_t pid = (pid_t)value;
    struct proc_bsdinfo info;
    int n = proc_pidinfo(pid, PROC_PIDTBSDINFO, 0, &info, sizeof(info));
    if (n != (int)sizeof(info) || info.pbi_pid != (uint32_t)pid) {
        perror("proc_pidinfo"); return 1;
    }
    printf("{\"pid\":%u,\"ppid\":%u,\"pgid\":%u,\"uid\":%u,\"status\":%u,\"start_sec\":%llu,\"start_usec\":%llu}\n",
      info.pbi_pid, info.pbi_ppid, info.pbi_pgid, info.pbi_uid, info.pbi_status,
      (unsigned long long)info.pbi_start_tvsec, (unsigned long long)info.pbi_start_tvusec);
    return 0;
}
