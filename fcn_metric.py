
def metric_system(convert, start, end):

    if start == end:
        return convert
    prefix_dict = {'tera': 12,
                   'giga': 9,
                   'mega': 6,
                   'kilo': 3,
                   'hecto': 2,
                   'deca': 1,
                   'base': 0,
                   'deci': -1,
                   'centi': -2,
                   'milli': -3,
                   'micro': -6,
                   'nano': -9,
                   'pico': -12}

    exp_start = prefix_dict[start]
    exp_end = prefix_dict[end]
    exp = abs(exp_start) + abs(exp_end)
    if exp_start > exp_end:
        return convert * 10 ** exp
    elif exp_start < exp_end:
        return convert * 10 ** -exp
    else:
        return convert


assert metric_system(1, 'base', 'deca') == 0.1
