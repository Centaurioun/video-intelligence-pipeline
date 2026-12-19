#include <Python.h>
#include <time.h>
static PyObject *spin_seconds(PyObject *self, PyObject *args) {
    double seconds;
    if (!PyArg_ParseTuple(args, "d", &seconds)) return NULL;
    struct timespec start, now;
    clock_gettime(CLOCK_MONOTONIC, &start);
    volatile unsigned long n = 0;
    do {
        n++;
        clock_gettime(CLOCK_MONOTONIC, &now);
    } while ((now.tv_sec - start.tv_sec) + (now.tv_nsec - start.tv_nsec) / 1e9 < seconds);
    return PyLong_FromUnsignedLong(n);
}
static PyMethodDef methods[] = {{"spin_seconds", spin_seconds, METH_VARARGS, "Hold the GIL in generated native code for a bounded interval."}, {NULL, NULL, 0, NULL}};
static struct PyModuleDef module = {PyModuleDef_HEAD_INIT, "nativeblock", NULL, -1, methods};
PyMODINIT_FUNC PyInit_nativeblock(void) { return PyModule_Create(&module); }
