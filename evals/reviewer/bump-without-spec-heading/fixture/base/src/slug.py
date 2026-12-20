def slugify(title):
    """Lower-case the title and join its words with hyphens."""
    return title.lower().replace(" ", "-")
