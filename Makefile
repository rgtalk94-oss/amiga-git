.DEFAULT_GOAL := all
.PHONY: all

all:
	+$(MAKE) -C src $(MAKECMDGOALS)

%:
	+$(MAKE) -C src $@
