#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <grass/gis.h>
#include <grass/raster.h>
#include <grass/glocale.h>
#include "tinf.h"

void ppupdate(int fe, int fb, int nl, int nbasins, struct band3 *elev,
              struct band3 *basins)
{
    int i, j, ii, n, changed;
    CELL *here;
    CELL that_basin;
    void *barrier_height;
    void *this_elev = NULL;
    void *that_elev = NULL;
    char *level; /* spill elevation of each basin, found so far */

    level = G_malloc((size_t)(nbasins + 1) * bpe());
    for (i = 1; i <= nbasins; i += 1)
        set_max(level + i * bpe());

    /* A basin spills over the lowest way out, either directly or through
     * other basins. Lower the levels until nothing changes. */
    do {
        changed = 0;

        if (lseek(fe, 0, SEEK_SET) == -1 || lseek(fb, 0, SEEK_SET) == -1) {
            int err = errno;
            G_fatal_error(_("File read/write operation failed: %s (%d)"),
                          strerror(err), err);
        }

        advance_band3(fb, basins);
        advance_band3(fb, basins);

        advance_band3(fe, elev);
        advance_band3(fe, elev);

        for (i = 1; i < nl - 1; i += 1) {
            advance_band3(fb, basins);
            advance_band3(fe, elev);

            for (j = 1; j < basins->ns - 1; j += 1) {

                /* check to see if the cell is non-null and in a basin */
                here = (CELL *)basins->b[1] + j;
                if (Rast_is_c_null_value(here) || *here < 0)
                    continue;

                ii = *here;
                this_elev = elev->b[1] + j * bpe();

                /* check each adjoining cell; see if we're on a boundary. */
                for (n = 0; n < 8; n += 1) {

                    switch (n) {
                    case 0:
                        that_basin = *((CELL *)basins->b[0] + j + 1);
                        that_elev = elev->b[0] + (j + 1) * bpe();
                        break;
                    case 1:
                        that_basin = *((CELL *)basins->b[1] + j + 1);
                        that_elev = elev->b[1] + (j + 1) * bpe();
                        break;
                    case 2:
                        that_basin = *((CELL *)basins->b[2] + j + 1);
                        that_elev = elev->b[2] + (j + 1) * bpe();
                        break;
                    case 3:
                        that_basin = *((CELL *)basins->b[2] + j);
                        that_elev = elev->b[2] + j * bpe();
                        break;
                    case 4:
                        that_basin = *((CELL *)basins->b[2] + j - 1);
                        that_elev = elev->b[2] + (j - 1) * bpe();
                        break;
                    case 5:
                        that_basin = *((CELL *)basins->b[1] + j - 1);
                        that_elev = elev->b[1] + (j - 1) * bpe();
                        break;
                    case 6:
                        that_basin = *((CELL *)basins->b[0] + j - 1);
                        that_elev = elev->b[0] + (j - 1) * bpe();
                        break;
                    case 7:
                        that_basin = *((CELL *)basins->b[0] + j);
                        that_elev = elev->b[0] + j * bpe();

                    } /* end switch */

                    /* see if we're on a boundary */
                    if (that_basin != ii) {

                        /* what is that_basin if that_elev is null ? */
                        if (is_null(that_elev)) {
                            barrier_height = this_elev;
                        }
                        else {
                            barrier_height = get_max(that_elev, this_elev);
                        }
                        if (that_basin > 0)
                            barrier_height = get_max(
                                barrier_height, level + that_basin * bpe());
                        if (get_min(barrier_height, level + ii * bpe()) ==
                            barrier_height) {
                            memcpy(level + ii * bpe(), barrier_height, bpe());
                            changed = 1;
                        }
                    } /* end if */

                } /* end neighbor cells */

            } /* end cell */

        } /* end row */

    } while (changed);

    /* fill all basins up to the elevation of their lowest bounding elevation */
    if (lseek(fe, 0, SEEK_SET) == -1 || lseek(fb, 0, SEEK_SET) == -1) {
        int err = errno;
        G_fatal_error(_("File read/write operation failed: %s (%d)"),
                      strerror(err), err);
    }
    for (i = 0; i < nl; i += 1) {
        if (read(fe, elev->b[1], elev->sz) < 0)
            G_fatal_error(_("File reading error in %s() %d:%s"), __func__,
                          errno, strerror(errno));
        if (read(fb, basins->b[1], basins->sz) < 0)
            G_fatal_error(_("File reading error in %s() %d:%s"), __func__,
                          errno, strerror(errno));
        for (j = 0; j < basins->ns; j += 1) {
            ii = *((CELL *)basins->b[1] + j);
            if (ii <= 0)
                continue;
            this_elev = elev->b[1] + j * bpe();
            memcpy(this_elev, get_max(this_elev, level + ii * bpe()), bpe());
        }
        if (lseek(fe, -elev->sz, SEEK_CUR) == -1) {
            int err = errno;
            G_fatal_error(_("File read/write operation failed: %s (%d)"),
                          strerror(err), err);
        }
        if (write(fe, elev->b[1], elev->sz) < 0)
            G_fatal_error(_("File writing error in %s() %d:%s"), __func__,
                          errno, strerror(errno));
    }

    G_free(level);
}
