def paginate(items, page, size):
    if page < 1 or size < 1:
        raise ValueError("Invalid page or size")
    return items[(page - 1) * size:page * size]
