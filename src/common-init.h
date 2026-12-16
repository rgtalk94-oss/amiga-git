#ifndef COMMON_INIT_H
#define COMMON_INIT_H

void init_git(const char **argv);
#ifdef __AMIGA__
void git_amiga_debug(const char *component, const char *event);
#else
static inline void git_amiga_debug(const char *component, const char *event)
{
	(void)component;
	(void)event;
}
#endif

#endif /* COMMON_INIT_H */
