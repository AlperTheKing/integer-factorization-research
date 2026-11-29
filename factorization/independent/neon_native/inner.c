/* Exact scalar byte sieve and ordered verification for the frozen Neon SIQS. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

typedef unsigned __int128 Word;
typedef __int128 Signed;
enum { MAX_FB = 800, MAX_A = 8, MAX_TILE = 3500, MAX_SIZE = 65536 };
typedef struct {
  unsigned p[MAX_FB], logp[MAX_FB], root1[MAX_FB];
  int root2[MAX_FB];
  unsigned a_indices[MAX_A], tile_indices[6], sieve_indices[MAX_FB];
  unsigned nfb, na, nt, ns, M, size, period, limit, lbits;
  int painted;
  int lookup[16384];
  unsigned char tile[MAX_TILE], sieve[MAX_SIZE];
  int64_t a, b;
  Signed c;
} Family;

static void destroy(PyObject *cap) {
  void *ptr = PyCapsule_GetPointer(cap, "neon.family");
  if (ptr)
    PyMem_Free(ptr);
}

static int integers(PyObject *values, unsigned *out, unsigned capacity,
                    unsigned *length) {
  if (!PyList_Check(values) || PyList_GET_SIZE(values) > (Py_ssize_t)capacity) {
    PyErr_SetString(PyExc_ValueError, "unexpected array length");
    return 0;
  }
  *length = (unsigned)PyList_GET_SIZE(values);
  for (unsigned i = 0; i < *length; ++i) {
    unsigned long x = PyLong_AsUnsignedLong(PyList_GET_ITEM(values, i));
    if (PyErr_Occurred())
      return 0;
    if (x > UINT32_MAX) {
      PyErr_SetString(PyExc_OverflowError, "word index");
      return 0;
    }
    out[i] = (unsigned)x;
  }
  return 1;
}

static PyObject *family(PyObject *self, PyObject *args) {
  (void)self;
  PyObject *pr, *lg, *ai, *ti, *si;
  unsigned M, period, limit, lbits, log_count;
  if (!PyArg_ParseTuple(args, "OOOOOIIII", &pr, &lg, &ai, &ti, &si, &M, &period,
                        &limit, &lbits))
    return NULL;
  if (!M || M > MAX_SIZE / 2 || !period || period > MAX_TILE || period % 8 ||
      !limit) {
    PyErr_SetString(PyExc_ValueError, "unexpected sieve dimensions");
    return NULL;
  }
  Family *f = PyMem_Malloc(sizeof(*f));
  if (!f)
    return PyErr_NoMemory();
  if (!integers(pr, f->p, MAX_FB, &f->nfb) ||
      !integers(lg, f->logp, MAX_FB, &log_count) ||
      !integers(ai, f->a_indices, MAX_A, &f->na) ||
      !integers(ti, f->tile_indices, 6, &f->nt) ||
      !integers(si, f->sieve_indices, MAX_FB, &f->ns)) {
    PyMem_Free(f);
    return NULL;
  }
  if (!f->nfb || log_count != f->nfb || f->p[0] != 2)
    goto invalid;
  memset(f->lookup, 0xff, sizeof(f->lookup));
  for (unsigned i = 0; i < f->nfb; ++i) {
    unsigned p = f->p[i];
    if (p >= sizeof(f->lookup) / sizeof(*f->lookup) ||
        (i && p <= f->p[i - 1]) || f->logp[i] > 255)
      goto invalid;
    f->lookup[p] = (int)i;
  }
  for (unsigned i = 0; i < f->na; ++i)
    if (f->a_indices[i] >= f->nfb)
      goto invalid;
  for (unsigned i = 0; i < f->nt; ++i)
    if (f->tile_indices[i] >= f->nfb)
      goto invalid;
  for (unsigned i = 0; i < f->ns; ++i)
    if (f->sieve_indices[i] >= f->nfb)
      goto invalid;
  f->painted = 0;
  f->M = M;
  f->size = 2 * M;
  f->period = period;
  f->limit = limit;
  f->lbits = lbits;
  PyObject *cap = PyCapsule_New(f, "neon.family", destroy);
  if (!cap)
    PyMem_Free(f);
  return cap;
invalid:
  PyMem_Free(f);
  PyErr_SetString(PyExc_ValueError, "invalid frozen factor base or indices");
  return NULL;
}

static int mark(unsigned char *buf, unsigned size, unsigned start, unsigned p,
                unsigned logp) {
  for (unsigned j = start; j < size; j += p) {
    unsigned v = buf[j] + logp;
    if (v > 255) {
      PyErr_SetString(PyExc_ValueError, "byte must be in range(0, 256)");
      return 0;
    }
    buf[j] = (unsigned char)v;
  }
  return 1;
}

static int mark_indices(Family *f, unsigned char *buf, unsigned size,
                        const unsigned *indices, unsigned count) {
  for (unsigned i = 0; i < count; ++i) {
    unsigned idx = indices[i], p = f->p[idx], logp = f->logp[idx];
    if (!mark(buf, size, f->root1[idx], p, logp))
      return 0;
    if (f->root2[idx] >= 0 &&
        !mark(buf, size, (unsigned)f->root2[idx], p, logp))
      return 0;
  }
  return 1;
}

static PyObject *paint(PyObject *self, PyObject *args) {
  (void)self;
  PyObject *cap, *r1, *r2;
  long long a, b, hi;
  unsigned long long lo;
  if (!PyArg_ParseTuple(args, "OOOLLKL", &cap, &r1, &r2, &a, &b, &lo, &hi))
    return NULL;
  Family *f = PyCapsule_GetPointer(cap, "neon.family");
  if (!f)
    return NULL;
  f->painted = 0;
  unsigned nr;
  if (!integers(r1, f->root1, MAX_FB, &nr))
    return NULL;
  if (nr != f->nfb || !PyList_Check(r2) ||
      PyList_GET_SIZE(r2) != (Py_ssize_t)nr || a <= 0 ||
      hi > (INT64_C(1) << 56) || hi < -(INT64_C(1) << 56)) {
    PyErr_SetString(PyExc_ValueError,
                    "unexpected polynomial width or root table");
    return NULL;
  }
  for (unsigned i = 0; i < nr; ++i) {
    long r = PyLong_AsLong(PyList_GET_ITEM(r2, i));
    if (PyErr_Occurred())
      return NULL;
    if (f->root1[i] >= f->p[i] || r < -1 || r >= (long)f->p[i]) {
      PyErr_SetString(PyExc_ValueError, "invalid root");
      return NULL;
    }
    f->root2[i] = (int)r;
  }
  f->a = a;
  f->b = b;
  f->c = (Signed)hi * ((Signed)1 << 64) + lo;
  for (unsigned j = 0; j < 8; ++j) {
    unsigned y = (j - f->M) & 7u;
    unsigned residue =
        (((unsigned)a * y + (unsigned)b) * y + (unsigned)lo) & 7u;
    f->tile[j] = residue == 0 ? 6 : residue % 4 == 0 ? 4 : 2;
  }
  for (unsigned j = 8; j < f->period; j += 8)
    memcpy(f->tile + j, f->tile, 8);
  if (!mark_indices(f, f->tile, f->period, f->tile_indices, f->nt))
    return NULL;
  for (unsigned j = 0; j < f->size; j += f->period) {
    unsigned count = f->size - j;
    if (count > f->period)
      count = f->period;
    memcpy(f->sieve + j, f->tile, count);
  }
  if (!mark_indices(f, f->sieve, f->size, f->sieve_indices, f->ns))
    return NULL;
  f->painted = 1;
  Py_RETURN_NONE;
}

static unsigned bit_length(Word v) {
  uint64_t high = (uint64_t)(v >> 64);
  if (high)
    return 128u - (unsigned)__builtin_clzll(high);
  return v ? 64u - (unsigned)__builtin_clzll((uint64_t)v) : 0;
}

static unsigned valuation(Word *v, unsigned p) {
  unsigned count = 0;
  while (*v > UINT64_MAX) {
    if (*v % p != 0)
      return count;
    *v /= p;
    ++count;
  }
  uint64_t word = (uint64_t)*v;
  while (word % p == 0) {
    word /= p;
    ++count;
  }
  *v = word;
  return count;
}

typedef struct {
  unsigned short idx, e;
} Factor;
static int append_row(PyObject *out, int y, unsigned sign, unsigned rem,
                      Factor *factors, unsigned nf) {
  PyObject *ls = PyList_New(nf);
  if (!ls)
    return 0;
  for (unsigned i = 0; i < nf; ++i) {
    PyObject *pair =
        Py_BuildValue("(II)", (unsigned)factors[i].idx, (unsigned)factors[i].e);
    if (!pair) {
      Py_DECREF(ls);
      return 0;
    }
    PyList_SET_ITEM(ls, i, pair);
  }
  PyObject *row = Py_BuildValue("(iIIN)", y, sign, rem, ls);
  if (!row)
    return 0;
  int ok = PyList_Append(out, row) == 0;
  Py_DECREF(row);
  return ok;
}

static PyObject *rows(PyObject *self, PyObject *args) {
  (void)self;
  PyObject *cap;
  unsigned lo, hi, threshold;
  if (!PyArg_ParseTuple(args, "OIII", &cap, &lo, &hi, &threshold))
    return NULL;
  Family *f = PyCapsule_GetPointer(cap, "neon.family");
  if (!f)
    return NULL;
  if (!f->painted || lo > hi || hi > f->size) {
    PyErr_SetString(PyExc_ValueError, "invalid chunk");
    return NULL;
  }
  PyObject *out = PyList_New(0);
  if (!out)
    return NULL;
  for (unsigned j = lo; j < hi; ++j) {
    unsigned sv = f->sieve[j];
    if (sv < threshold)
      continue;
    int y = (int)j - (int)f->M;
    Signed raw = ((Signed)f->a * y + f->b) * y + f->c;
    if (!raw)
      continue;
    Word v = (Word)(raw < 0 ? -raw : raw);
    Factor factors[MAX_FB + MAX_A + 6 + 2];
    unsigned nf = 0;
    uint64_t low = (uint64_t)v;
    unsigned two = low ? (unsigned)__builtin_ctzll(low)
                       : 64u + (unsigned)__builtin_ctzll((uint64_t)(v >> 64));
    if (two) {
      factors[nf++] = (Factor){0, two};
      v >>= two;
    }
    for (unsigned i = 0; i < f->nt; ++i) {
      unsigned idx = f->tile_indices[i], p = f->p[idx], r = j % p;
      if (r == f->root1[idx] || (int)r == f->root2[idx])
        factors[nf++] = (Factor){idx, valuation(&v, p)};
    }
    for (unsigned i = 0; i < f->na; ++i) {
      unsigned idx = f->a_indices[i];
      factors[nf++] = (Factor){idx, 1 + valuation(&v, f->p[idx])};
    }
    int rem = (int)sv - (int)f->tile[j % f->period];
    if (v > 1 && rem > 0) {
      if (2 * bit_length(v) > f->lbits + (unsigned)rem + 18)
        continue;
      for (unsigned i = 0; i < f->ns; ++i) {
        unsigned idx = f->sieve_indices[i], p = f->p[idx],
                 weight = f->logp[idx];
        if (rem < (int)weight || (v <= f->limit && p * p > v))
          break;
        unsigned r = j % p;
        if (r == f->root1[idx] || (int)r == f->root2[idx]) {
          rem -= (int)weight;
          factors[nf++] = (Factor){idx, valuation(&v, p)};
          if (v == 1)
            break;
        }
      }
    }
    if (v > 1 && v <= f->p[f->nfb - 1]) {
      int idx = f->lookup[(unsigned)v];
      if (idx < 0)
        continue;
      factors[nf++] = (Factor){(unsigned)idx, 1};
      v = 1;
    }
    if (v <= f->limit &&
        !append_row(out, y, raw < 0, (unsigned)v, factors, nf)) {
      Py_DECREF(out);
      return NULL;
    }
  }
  return out;
}

static PyObject *scores(PyObject *self, PyObject *obj) {
  (void)self;
  Family *f = PyCapsule_GetPointer(obj, "neon.family");
  if (!f)
    return NULL;
  if (!f->painted) {
    PyErr_SetString(PyExc_ValueError, "paint the polynomial first");
    return NULL;
  }
  return PyBytes_FromStringAndSize((const char *)f->sieve, f->size);
}

static PyMethodDef methods[] = {{"family", family, METH_VARARGS, NULL},
                                {"paint", paint, METH_VARARGS, NULL},
                                {"rows", rows, METH_VARARGS, NULL},
                                {"scores", scores, METH_O, NULL},
                                {NULL, NULL, 0, NULL}};
static struct PyModuleDef module = {PyModuleDef_HEAD_INIT,
                                    "_neon_inner",
                                    NULL,
                                    -1,
                                    methods,
                                    NULL,
                                    NULL,
                                    NULL,
                                    NULL};
PyMODINIT_FUNC PyInit__neon_inner(void) { return PyModule_Create(&module); }
