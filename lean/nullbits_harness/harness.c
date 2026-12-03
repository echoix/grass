/* Differential-test harness: the functions in extracted.inc are copied verbatim
 * from lib/raster/null_val.c. Only G_fatal_error and the size helper are stubbed
 * (the helper is copied from lib/raster/alloc_cell.c). A fatal error is reported
 * as the line "FATAL" and the test case continues with no call made.
 * Input on stdin, one case per line:
 *   P n b0..b(n-1)              convert_01_flags, then convert_flags_01
 *   I cols                      init_null_bits
 *   S ncols col n f0..f(size-1) z0..z(n-1)   set_flags_from_01_random
 * Output: the return values and the resulting bytes, hex.
 */
#include <setjmp.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static jmp_buf jb;
static void G_fatal_error(const char *fmt, ...) { (void)fmt; longjmp(jb, 1); }
#define _(x) x

static int Rast__null_bitstream_size(int cols)
{
    if (cols <= 0)
        G_fatal_error(_("Rast__null_bitstream_size: cols (%d) is negative"), cols);
    return cols / 8 + (cols % 8 != 0);
}

void Rast__convert_01_flags(const char *, unsigned char *, int);
#include "extracted.inc"

int main(void)
{
    char t[2];
    while (scanf(" %1s", t) == 1) {
        if (t[0] == 'P') {
            int n;
            scanf("%d", &n);
            int sz = n > 0 ? Rast__null_bitstream_size(n) : 1;
            char *z = malloc(n > 0 ? n : 1), *z2 = malloc(n > 0 ? n : 1);
            unsigned char *f = malloc(sz);
            for (int i = 0; i < n; i++) { int b; scanf("%d", &b); z[i] = (char)b; }
            if (setjmp(jb)) { puts("FATAL"); free(z); free(z2); free(f); continue; }
            Rast__convert_01_flags(z, f, n);
            for (int i = 0; i < sz; i++) printf("%02x", f[i]);
            printf(" ");
            Rast__convert_flags_01(z2, f, n);
            for (int i = 0; i < n; i++) printf("%d", z2[i]);
            printf("\n");
            free(z); free(z2); free(f);
        }
        else if (t[0] == 'J') {
            /* Large cols: print the size and the last two bytes only. Signed
             * overflow is undefined behavior, so build this without the
             * undefined-behavior sanitizer and with -fwrapv (see README.md). */
            int cols;
            scanf("%d", &cols);
            int sz = Rast__null_bitstream_size(cols);
            unsigned char *f = malloc(sz);
            Rast__init_null_bits(f, cols);
            printf("%d %02x%02x\n", sz, f[sz - 2], f[sz - 1]);
            free(f);
        }
        else if (t[0] == 'I') {
            int cols;
            scanf("%d", &cols);
            int sz = cols > 0 ? Rast__null_bitstream_size(cols) : 1;
            unsigned char *f = malloc(sz);
            if (setjmp(jb)) { puts("FATAL"); free(f); continue; }
            Rast__init_null_bits(f, cols);
            for (int i = 0; i < sz; i++) printf("%02x", f[i]);
            printf("\n");
            free(f);
        }
        else {
            int ncols, col, n;
            scanf("%d %d %d", &ncols, &col, &n);
            int sz = ncols > 0 ? Rast__null_bitstream_size(ncols) : 0;
            unsigned char *f = malloc(sz);
            char *z = malloc(n > 0 ? n : 1);
            for (int i = 0; i < sz; i++) { int b; scanf("%x", &b); f[i] = (unsigned char)b; }
            for (int i = 0; i < n; i++) { int b; scanf("%d", &b); z[i] = (char)b; }
            if (setjmp(jb)) { puts("FATAL"); free(f); free(z); continue; }
            int r = G__set_flags_from_01_random(z, f, col, n, ncols);
            printf("%d ", r);
            for (int i = 0; i < sz; i++) printf("%02x", f[i]);
            printf("\n");
            free(f); free(z);
        }
    }
    return 0;
}
