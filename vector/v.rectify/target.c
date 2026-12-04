#include <string.h>
#include <stdio.h>
#include <unistd.h>
#include <grass/gis.h>
#include <grass/imagery.h>
#include <grass/glocale.h>
#include "global.h"

int get_target(char *group)
{
    char location[GMAPSET_MAX];
    char mapset[GMAPSET_MAX];
    char buf[1024];
    int stat;

    if (group && *group) {
        if (!I_get_target(group, location, mapset))
            G_fatal_error(_("Target information for group <%s> missing\n"
                            "Please run i.target for group %s"),
                          group, group);
    }
    else {
        snprintf(location, sizeof(location), "%s", G_location());
        snprintf(mapset, sizeof(mapset), "%s", G_mapset());
    }

    snprintf(buf, sizeof(buf), "%s/%s", G_gisdbase(), location);
    if (access(buf, 0) != 0)
        G_fatal_error(_("Target project <%s> not found\n"
                        "Please run i.target for group %s"),
                      location, group);
    select_target_env();
    G_setenv_nogisrc("LOCATION_NAME", location);
    stat = G_mapset_permissions(mapset);
    if (stat > 0) {
        G_setenv_nogisrc("MAPSET", mapset);
        select_current_env();
        return 1;
    }
    if (stat == 0)
        G_fatal_error(_("Mapset <%s> in target project <%s> - permission "
                        "denied\nPlease run i.target for group %s"),
                      mapset, location, group);
    G_fatal_error(_("Mapset <%s> in target project <%s> - not found\n"
                    "Please run i.target for group %s"),
                  mapset, location, group);
    return 1; /* never reached */
}
