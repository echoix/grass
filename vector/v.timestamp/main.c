/****************************************************************************
 *
 * MODULE:       v.timestamp
 *
 * AUTHOR(S):    Soeren Gebbert <soerengebbert googlemail.com>
 *               based on r.timestamp from Michael Shapiro, CERL (original
 *               contributor)
 *
 * PURPOSE:      Print/add/remove a timestamp for a vector map
 * SPDX-FileCopyrightText: 2012 GRASS Development Team
 * SPDX-License-Identifier: GPL-2.0-or-later
 *
 *****************************************************************************/
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <grass/gis.h>
#include <grass/glocale.h>

int main(int argc, char *argv[])
{
    struct GModule *module;
    struct Option *map, *layer, *date;
    struct TimeStamp ts;
    char *name;
    const char *mapset;
    int modify;

    G_gisinit(argv[0]);

    module = G_define_module();
    G_add_keyword(_("vector"));
    G_add_keyword(_("metadata"));
    G_add_keyword(_("timestamp"));
    G_add_keyword(_("time"));
    module->label = _("Modifies a timestamp for a vector map.");
    module->description = _("Print/add/remove a timestamp for a vector map.");

    map = G_define_standard_option(G_OPT_V_MAP);
    layer = G_define_standard_option(G_OPT_V_FIELD);

    date = G_define_option();
    date->key = "date";
    date->key_desc = "timestamp";
    date->required = NO;
    date->type = TYPE_STRING;
    date->label = _("Datetime, datetime1/datetime2, or 'none' to remove");
    date->description =
        _("Format: '15 jan 1994' (absolute) or '2 years' (relative)");

    if (G_parser(argc, argv))
        exit(EXIT_FAILURE);

    name = map->answer;

    modify = date->answer != NULL;

    if (modify)
        mapset = G_find_vector(name, G_mapset());
    else
        mapset = G_find_vector(name, "");

    /* A qualified name is found even in another mapset. */
    if (mapset == NULL || (modify && strcmp(mapset, G_mapset()) != 0)) {
        G_fatal_error(_("Vector map <%s> not found %s"), name,
                      modify ? "in current mapset" : "");
        exit(EXIT_FAILURE);
    }

    if (!modify) {
        if (G_read_vector_timestamp(name, layer->answer, mapset, &ts) == 1) {
            G_write_timestamp(stdout, &ts);
            exit(EXIT_SUCCESS);
        }
        else
            exit(EXIT_FAILURE);
    }
    if (strcmp(date->answer, "none") == 0) {
        if (G_remove_vector_timestamp(name, layer->answer) < 0)
            G_fatal_error(_("Unable to remove timestamp of vector map <%s>"),
                          name);
        exit(EXIT_SUCCESS);
    }

    if (G_scan_timestamp(&ts, date->answer) != 1)
        G_fatal_error("Timestamp format is invalid");

    if (G_write_vector_timestamp(name, layer->answer, &ts) != 1)
        G_fatal_error(_("Unable to write timestamp of vector map <%s>"), name);

    exit(EXIT_SUCCESS);
}
