/* Reproducers for the two NullBits findings; see README.md. */
#include <stdio.h>

#define G_fatal_error(...) (void)0
#define _(x) x
static int Rast__null_bitstream_size(int cols) { return cols / 8 + (cols % 8 != 0); }
void Rast__convert_01_flags(const char *, unsigned char *, int);
#include "extracted.inc"

int main(void)
{
    /* 1: a flag value other than 0/1 corrupts neighbouring bits. */
    char z[3] = {0, 2, 1}, back[3];
    unsigned char f[1];
    Rast__convert_01_flags(z, f, 3);
    Rast__convert_flags_01(back, f, 3);
    printf("pack {0,2,1}: 0x%02x, unpacked {%d,%d,%d} (expected 0x60, {0,1,1} if 2 meant true)\n",
           f[0], back[0], back[1], back[2]);

    /* 2: col + n > ncols writes padding bits (bits 3 and 4 of a 3-bit stream). */
    char ones[4] = {1, 1, 1, 1};
    unsigned char g[1] = {0};
    G__set_flags_from_01_random(ones, g, 1, 4, 3);
    printf("set col=1 n=4 ncols=3: 0x%02x (padding bits 0x18 set: %s)\n", g[0],
           (g[0] & 0x1f) ? "yes" : "no");
    return 0;
}
