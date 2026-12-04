#include <stdlib.h>
#include <string.h>
#include "global.h"

int get_control_points(struct Image_Group *group, int order)
{
    if (!I_get_control_points(group->name, &group->control_points))
        exit(0);

    G_verbose_message(_("Computing equations..."));

    if (order == 0) {
        switch (I_compute_georef_equations_tps(&group->control_points,
                                               &group->E12_t, &group->N12_t,
                                               &group->E21_t, &group->N21_t)) {
        case 0:
            G_fatal_error(_("Control Point file for group <%s@%s> - Not "
                            "enough active control points for thin plate "
                            "spline."),
                          group->name, G_mapset());
            break;
        case -1:
            G_fatal_error(_("Control Point file for group <%s@%s> - Poorly "
                            "placed control points. Can not generate the "
                            "transformation equation."),
                          group->name, G_mapset());
            break;
        case -2:
            G_fatal_error(_("Control Point file for group <%s@%s> - Not "
                            "enough memory to solve transformation "
                            "equations."),
                          group->name, G_mapset());
            break;
        case -3:
            G_fatal_error(_("Control Point file for group <%s@%s> - Invalid "
                            "order."),
                          group->name, G_mapset());
            break;
        default:
            return 1;
        }
    }
    else {
        switch (I_compute_georef_equations(&group->control_points, group->E12,
                                           group->N12, group->E21, group->N21,
                                           order)) {
        case 0:
            G_fatal_error(_("Control Point file for group <%s@%s> - Not "
                            "enough active control points for current order, "
                            "%d are required."),
                          group->name, G_mapset(),
                          (order + 1) * (order + 2) / 2);
            break;
        case -1:
            G_fatal_error(_("Control Point file for group <%s@%s> - Poorly "
                            "placed control points. Can not generate the "
                            "transformation equation."),
                          group->name, G_mapset());
            break;
        case -2:
            G_fatal_error(_("Control Point file for group <%s@%s> - Not "
                            "enough memory to solve transformation "
                            "equations."),
                          group->name, G_mapset());
            break;
        case -3:
            G_fatal_error(_("Control Point file for group <%s@%s> - Invalid "
                            "order"),
                          group->name, G_mapset());
            break;
        default:
            return 1;
        }
    }

    return 0;
}
