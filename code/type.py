
def type(mergehh):
    ls = mergehh.columns
    print(ls)
    for c in ls:
        print(c)
        print(type(mergehh[c].loc[0]))