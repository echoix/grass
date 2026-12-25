#include <stdlib.h>
#include "proto.h"

#include <grass/glocale.h>

static void *find_flag(const struct context *ctx, int key)
{
    struct Flag *flag;

    for (flag = ctx->first_flag; flag; flag = flag->next_flag)
        if (flag->key == key)
            return flag;

    return NULL;
}

static void *find_option(const struct context *ctx, const char *key)
{
    struct Option *option;

    for (option = ctx->first_option; option; option = option->next_opt)
        if (G_strcasecmp(option->key, key) == 0)
            return option;

    return NULL;
}

static void add_rule(struct context *ctx, int type, const char *cmd,
                     const char *data)
{
    char **tokens;
    int ntokens;
    void **opts;
    int i;

    tokens = G_tokenize(data, ",");
    ntokens = G_number_of_tokens(tokens);

    /* G_option_rule() checks this too, but cannot name the script line. */
    if (ntokens < 2 && (type == RULE_REQUIRES || type == RULE_REQUIRES_ALL ||
                        type == RULE_EXCLUDES)) {
        fprintf(stderr, _("Too few options in \"%s\" rule at line %d\n"), cmd,
                ctx->line);
        exit(EXIT_FAILURE);
    }

    opts = G_malloc(ntokens * sizeof(void *));

    for (i = 0; i < ntokens; i++) {
        char *name = G_chop(tokens[i]);

        if (name[0] != '-')
            opts[i] = find_option(ctx, name);
        else
            /* A flag is exactly one character after the dash. */
            opts[i] = name[1] && !name[2] ? find_flag(ctx, name[1]) : NULL;
        if (!opts[i]) {
            fprintf(stderr,
                    _("Unknown option or flag \"%s\" in rule at line %d\n"),
                    name, ctx->line);
            exit(EXIT_FAILURE);
        }
    }

    G_free_tokens(tokens);

    G_option_rule(type, ntokens, opts);
}

void parse_rule(struct context *ctx, const char *cmd, const char *arg)
{
    if (G_strcasecmp(cmd, "exclusive") == 0) {
        add_rule(ctx, RULE_EXCLUSIVE, cmd, arg);
        return;
    }

    if (G_strcasecmp(cmd, "required") == 0) {
        add_rule(ctx, RULE_REQUIRED, cmd, arg);
        return;
    }

    if (G_strcasecmp(cmd, "requires") == 0) {
        add_rule(ctx, RULE_REQUIRES, cmd, arg);
        return;
    }

    if (G_strcasecmp(cmd, "requires_all") == 0) {
        add_rule(ctx, RULE_REQUIRES_ALL, cmd, arg);
        return;
    }

    if (G_strcasecmp(cmd, "excludes") == 0) {
        add_rule(ctx, RULE_EXCLUDES, cmd, arg);
        return;
    }

    if (G_strcasecmp(cmd, "collective") == 0) {
        add_rule(ctx, RULE_COLLECTIVE, cmd, arg);
        return;
    }

    if (G_strcasecmp(cmd, "end") == 0) {
        ctx->state = S_TOPLEVEL;
        return;
    }

    fprintf(stderr, _("Unknown rule type \"%s\" at line %d\n"), cmd, ctx->line);
}
