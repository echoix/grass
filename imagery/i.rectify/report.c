#include <grass/glocale.h>
#include "global.h"

int report(time_t rectify, int ok)
{
    int minutes, hours;
    time_t seconds;
    long ncells;

    G_message("%s", ok ? _("complete") : _("failed"));

    if (!ok)
        return 1;

    seconds = rectify;
    minutes = seconds / 60;
    hours = minutes / 60;
    minutes -= hours * 60;
    ncells = target_window.rows * target_window.cols;
    if (hours)
        G_verbose_message(
            _("%d rows, %d cols (%ld cells) completed in %d:%02d:%02d hours"),
            target_window.rows, target_window.cols, ncells, hours, minutes,
            (int)(seconds % 60));
    else
        G_verbose_message(
            _("%d rows, %d cols (%ld cells) completed in %d:%02d minutes"),
            target_window.rows, target_window.cols, ncells, minutes,
            (int)(seconds % 60));
    if (seconds)
        G_verbose_message(_("%.1f cells per minute"),
                          (60.0 * ncells) / ((double)seconds));

    G_message("-----------------------------------------------");

    return 1;
}
