import copy


def pathways(model, until, decide):
    """Run a model, and split it wherever there is something to decide.

    ``decide(model)`` is called after every time unit. It returns the options as
    ``{name: function}``, or None if there is nothing to decide. The run then goes on
    once for every option, in a copy with the same random numbers.

    Yields the path and the model at the end of every branch. A path is a tuple of
    ``(time, name)``.
    """
    branches = [((), model)]
    while branches:
        path, model = branches.pop()
        options = None
        while model.time < until and not options:
            model.run_for(1)
            options = decide(model) if model.time < until else None
        if not options:
            yield path, model
            continue
        for name, apply in options.items():
            branch = copy.deepcopy(model)
            apply(branch)
            branches.append(((*path, (model.time, name)), branch))
