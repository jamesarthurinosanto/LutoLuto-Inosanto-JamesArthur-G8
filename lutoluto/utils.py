def querystring_without_page(request):
    """Current GET params minus 'page', for building pagination links."""
    params = request.GET.copy()
    params.pop("page", None)
    return params.urlencode()
