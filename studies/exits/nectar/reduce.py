"""Necessary pruning, then the exact clauses. Compare ember."""

from paths import bits


def clean(g, masks, queue):
    while queue:
        i = queue.pop()
        here = masks[i]
        if here <= 2:
            # Wall or step 1. The origin lies outside the array.
            continue
        nb = g.nb[i]
        any_neighbor = 0
        for j in nb:
            options = masks[j]
            any_neighbor |= options
            if not options & 1:
                here &= 1 | (options << 1) | (options >> 1)
        here &= 1 | ((any_neighbor & ~1) << 1)
        if not here:
            return False
        if here != masks[i]:
            masks[i] = here
            queue.update(nb)
        if here & 1:
            continue
        for j in nb:
            # i has to open. j can precede it. j may also follow it or
            # stay closed if some other neighbor could supply the predecessor.
            other = 0
            for k in nb:
                if k != j:
                    other |= masks[k]
            supplied = here & ((other & ~1) << 1)
            allowed = (here >> 1) | (supplied << 1) | int(bool(supplied))
            kept = masks[j] & allowed
            if not kept:
                return False
            if kept != masks[j]:
                masks[j] = kept
                queue.update(g.nb[j])
                queue.add(j)
    return True


def prune(g, masks):
    masks = masks[:]
    if not clean(g, masks, set(range(len(masks)))):
        return None
    changed = True
    while changed:
        changed = False
        for i in sorted(range(len(masks)), key=lambda i: masks[i].bit_count()):
            if masks[i].bit_count() == 1:
                continue
            kept = 0
            for value in bits(masks[i]):
                trial = masks[:]
                trial[i] = value
                if clean(g, trial, set(g.nb[i]) | {i}):
                    kept |= value
            if not kept:
                return None
            if kept != masks[i]:
                masks[i] = kept
                changed = True
                if not clean(g, masks, set(g.nb[i]) | {i}):
                    return None
    return masks


def rules(g, masks):
    rows = set()

    def clause(*tests):
        out = []
        for j, mask in tests:
            value = masks[j] & mask
            if value == masks[j]:
                return
            if value:
                out.append((j, value))
        assert len(out) > 1
        rows.add(tuple(sorted(out)))

    for i, opts in enumerate(masks):
        if opts <= 2:
            continue
        for val in bits(opts & ~1):
            skip = i, opts ^ val
            for j in g.nb[i]:
                clause(skip, (j, 1 | (val << 1) | (val >> 1)))
            clause(skip, *((j, val >> 1) for j in g.nb[i]))
    return tuple(sorted(rows))
