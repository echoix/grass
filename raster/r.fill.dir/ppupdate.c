#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <grass/gis.h>
#include <grass/raster.h>
#include <grass/glocale.h>
#include "tinf.h"

/* Lowest barrier between two basins, or between a basin and the outside (0) */
struct edge {
    int a, b;
    DCELL height; /* holds a value of the elevation map type */
};

static int cmp_height(const void *v1, const void *v2)
{
    struct edge *e1 = (struct edge *)v1, *e2 = (struct edge *)v2;

    /* get_min() returns its second argument for equal values */
    if (get_min(&e1->height, &e2->height) == &e1->height)
        return -1;
    return get_min(&e2->height, &e1->height) == &e2->height;
}

static int cmp_basins(const void *v1, const void *v2)
{
    const struct edge *e1 = v1, *e2 = v2;

    if (e1->a != e2->a)
        return e1->a < e2->a ? -1 : 1;
    if (e1->b != e2->b)
        return e1->b < e2->b ? -1 : 1;
    return cmp_height(v1, v2);
}

/* Keep only the lowest edge of each pair of basins, return their number */
static size_t compact_edges(struct edge *edges, size_t n)
{
    size_t i, kept = 0;

    qsort(edges, n, sizeof(struct edge), cmp_basins);
    for (i = 0; i < n; i += 1) {
        if (kept == 0 || edges[i].a != edges[kept - 1].a ||
            edges[i].b != edges[kept - 1].b)
            edges[kept++] = edges[i];
    }
    return kept;
}

/* Find the spill elevation of each basin by joining basins over the lowest
 * barriers first (Kruskal's algorithm). Basins spill over the barrier which
 * joins their group to the outside. */
static void spill_levels(struct edge *edges, size_t nedges, int nbasins,
                         char *level)
{
    int i, a, b, tmp;
    size_t k;
    int *group, *size, *next;

    /* The members of a group form a ring through next[]. */
    group = G_malloc((size_t)(nbasins + 1) * sizeof(int));
    size = G_malloc((size_t)(nbasins + 1) * sizeof(int));
    next = G_malloc((size_t)(nbasins + 1) * sizeof(int));
    for (i = 0; i <= nbasins; i += 1) {
        group[i] = next[i] = i;
        size[i] = 1;
    }

    qsort(edges, nedges, sizeof(struct edge), cmp_height);
    for (k = 0; k < nedges; k += 1) {
        a = edges[k].a;
        b = edges[k].b;
        if (group[a] == group[b])
            continue;

        if (group[a] == group[0] || group[b] == group[0]) {
            tmp = group[a] == group[0] ? b : a;
            i = tmp;
            do {
                memcpy(level + i * bpe(), &edges[k].height, bpe());
                i = next[i];
            } while (i != tmp);
        }

        /* Relabel the smaller group (a), then splice the rings. */
        if (size[group[a]] > size[group[b]]) {
            tmp = a;
            a = b;
            b = tmp;
        }
        size[group[b]] += size[group[a]];
        i = a;
        do {
            group[i] = group[b];
            i = next[i];
        } while (i != a);
        tmp = next[a];
        next[a] = next[b];
        next[b] = tmp;
    }

    G_free(group);
    G_free(size);
    G_free(next);
}

void ppupdate(int fe, int fb, int nl, int nbasins, struct band3 *elev,
              struct band3 *basins)
{
    int i, j, ii, n;
    CELL *here;
    CELL that_basin;
    void *barrier_height;
    void *this_elev;
    void *that_elev;
    char *level; /* spill elevation of each basin */
    struct edge *edges;
    size_t nedges = 0, alloc = 4096;

    level = G_malloc((size_t)(nbasins + 1) * bpe());
    edges = G_malloc(alloc * sizeof(struct edge));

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
                    if (nedges == alloc) {
                        nedges = compact_edges(edges, nedges);
                        if (nedges > alloc / 2) {
                            alloc *= 2;
                            edges =
                                G_realloc(edges, alloc * sizeof(struct edge));
                        }
                    }
                    if (that_basin < 0)
                        that_basin = 0;
                    edges[nedges].a = MIN(ii, that_basin);
                    edges[nedges].b = MAX(ii, that_basin);
                    memcpy(&edges[nedges].height, barrier_height, bpe());
                    nedges += 1;
                } /* end if */

            } /* end neighbor cells */

        } /* end cell */

    } /* end row */

    nedges = compact_edges(edges, nedges);
    spill_levels(edges, nedges, nbasins, level);
    G_free(edges);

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
