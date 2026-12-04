#include <stdlib.h>
#include <string.h>
#include "global.h"

int get_conz_points(struct Ortho_Image_Group *group)
{
    if (!I_get_con_points(group->name, &group->control_points))
        group->control_points.count = 0;

    G_verbose_message(_("Computing equations..."));

    select_target_env();
    Compute_ortho_equation(group);
    select_current_env();

    switch (group->con_equation_stat) {
    case -1:
        G_fatal_error(_("Control Z Point file for group <%s@%s> - Poorly "
                        "placed control points. Can not generate the "
                        "transformation equation. Run OPTION 7 of "
                        "i.ortho.photo again!"),
                      group->name, G_mapset());
        break;
    case 0:
        G_fatal_error(_("Control Z Point file for group <%s@%s> - No active "
                        "Control Points! Can not generate the transformation "
                        "equation. Run OPTION 7 of i.ortho.photo!"),
                      group->name, G_mapset());
        break;
    default:
        return 1;
    }

    return 0;
}

int get_ref_points(struct Ortho_Image_Group *group)
{
    if (!I_get_ref_points(group->name, &group->photo_points))
        exit(0);

    Compute_ref_equation(group);
    switch (group->ref_equation_stat) {
    case -1:
        G_fatal_error(_("Reference Point file for group <%s@%s> - Poorly "
                        "placed reference points. Can not generate the "
                        "transformation equation. Run OPTION 5 of "
                        "i.ortho.photo again!"),
                      group->name, G_mapset());
        break;

    case 0:
        G_fatal_error(_("Reference Point file for group <%s@%s> - No active "
                        "reference points. Can not generate the "
                        "transformation equation. Run OPTION 5 of "
                        "i.ortho.photo!"),
                      group->name, G_mapset());
        break;
    default:
        return 1;
    }

    return 0;
}
