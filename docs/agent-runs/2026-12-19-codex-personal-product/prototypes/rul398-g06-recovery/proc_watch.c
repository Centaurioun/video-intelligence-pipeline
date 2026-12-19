#include <sys/types.h>
#include <sys/event.h>
#include <sys/time.h>
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(int argc, char **argv) {
    if (argc != 2) return 64;
    char *end = NULL; long n = strtol(argv[1], &end, 10);
    if (!end || *end || n <= 0) return 64;
    int kq = kqueue(); if (kq < 0) { perror("kqueue"); return 1; }
    struct kevent change, event;
    EV_SET(&change, (uintptr_t)n, EVFILT_PROC, EV_ADD | EV_ENABLE, NOTE_EXIT, 0, NULL);
    if (kevent(kq, &change, 1, NULL, 0, NULL) < 0) { perror("kevent add"); return 2; }
    puts("ARMED"); fflush(stdout);
    char line[16]; if (!fgets(line, sizeof(line), stdin)) return 3;
    struct timespec timeout = {.tv_sec=3, .tv_nsec=0};
    int got = kevent(kq, NULL, 0, &event, 1, &timeout);
    if (got < 0) { perror("kevent wait"); return 4; }
    if (got == 0) { puts("TIMEOUT"); return 5; }
    printf("NOTE_EXIT pid=%llu flags=%u fflags=%u data=%lld\n", (unsigned long long)event.ident, event.flags, event.fflags, (long long)event.data);
    return 0;
}
