#include <unistd.h>
#include <stdlib.h>
#include <errno.h>
#include <string.h>
#include <grass/gis.h>
#include <grass/raster.h>
#include <grass/glocale.h>

/* order cells by row, then column */
static int compare_cells(const void *a, const void *b)
{
    const int *x = a, *y = b;

    return x[0] != y[0] ? x[0] - y[0] : x[1] - y[1];
}

/* assign flag to the cell at start and to all cells connected to it, using
 * an explicit stack because areas can be too large for recursion */
static void label_area(int flag, int *cells, int sz, int start, int *stack)
{
    int di, dj, top;
    int key[2];
    int *cell, *next;

    cells[start + 2] = flag;
    stack[0] = start;
    top = 1;

    while (top > 0) {
        cell = cells + stack[--top];
        for (di = -1; di <= 1; di++) {
            for (dj = -1; dj <= 1; dj++) {
                key[0] = cell[0] + di;
                key[1] = cell[1] + dj;
                next =
                    bsearch(key, cells, sz / 3, 3 * sizeof(int), compare_cells);
                if (next && next[2] == 0) {
                    next[2] = flag;
                    stack[top++] = next - cells;
                }
            }
        }
    }
}

/* scan the direction file and construct a list of all cells with negative
 * values.  The list will contain the row and column of the cell and a space
 * to include the polygon number */

int dopolys(int fd, int fm, int nl, int ns)
{
    int cnt, i, j, found, flag;
    int bufsz, cellsz;
    int *cells;
    int *dir;
    int *stack;

    bufsz = ns * sizeof(int);
    dir = (int *)G_calloc(ns, sizeof(int));
    cellsz = 3 * ns;
    cells = (int *)G_malloc(cellsz * sizeof(int));

    found = 0;

    if (lseek(fd, bufsz, SEEK_SET) == -1) {
        int err = errno;
        G_fatal_error(_("File read/write operation failed: %s (%d)"),
                      strerror(err), err);
    }
    for (i = 1; i < nl - 1; i += 1) {
        if (read(fd, dir, bufsz) < 0)
            G_fatal_error(_("File reading error in %s() %d:%s"), __func__,
                          errno, strerror(errno));
        for (j = 1; j < ns - 1; j += 1) {
            if (Rast_is_c_null_value(&dir[j]) || dir[j] >= 0)
                continue;
            cells[found++] = i;
            cells[found++] = j;
            cells[found++] = 0;

            if (found >= cellsz) {
                cellsz += 3 * ns;
                cells = (int *)G_realloc(cells, cellsz * sizeof(int));
            }
        }
    }
    if (found == 0) {
        G_free(cells);
        G_free(dir);
        return 0;
    }
    /* Loop through the list, assigning polygon numbers to unassigned entries
       and carrying the same assignment over to all connected cells */

    flag = 0;
    stack = G_malloc(found / 3 * sizeof(int));
    for (i = 0; i < found; i += 3) {
        if (cells[i + 2] == 0) {
            flag += 1;
            label_area(flag, cells, found, i, stack);
        }
    }
    G_free(stack);
    G_message(n_("Found %d unresolved area", "Found %d unresolved areas", flag),
              flag);

    /* Compose a new raster map to contain the resulting assignments */
    if (lseek(fm, 0, SEEK_SET) == -1) {
        int err = errno;
        G_fatal_error(_("File read/write operation failed: %s (%d)"),
                      strerror(err), err);
    }
    cnt = 0;
    for (i = 0; i < nl; i += 1) {
        for (j = 0; j < ns; j += 1)
            dir[j] = -1;
        while (cnt < found && cells[cnt] == i) {
            dir[cells[cnt + 1]] = cells[cnt + 2];
            cnt += 3;
        }
        if (write(fm, dir, bufsz) < 0)
            G_fatal_error(_("File writing error in %s() %d:%s"), __func__,
                          errno, strerror(errno));
    }

    G_free(cells);
    G_free(dir);

    return flag;
}
