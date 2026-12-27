from demoparts.assistant import limits


def assistant(request):
    # The function itself, so that only pages with the shop menu ask the database.
    return {'assistant_is_on': limits.is_on}
