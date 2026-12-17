"""Futoshiki solver: propagation plus hidden singles, then search.

Each cell keeps a bitmask of the values it can still take (bit v-1 for
value v).  Three deductions run to a fixed point before any guess:

* a cell down to one value removes that value from its row and column;
* an inequality a < b trims a below b's largest remaining value and
  b above a's smallest remaining value, so bounds travel through
  empty cells along inequality chains;
* a value that fits in only one cell of a row or column (a hidden
  single) is placed there.  Only rows and columns whose cells changed
  since the last scan are rescanned, tracked as a dirty-unit bitmask.

Search then branches on the undecided cell with the fewest remaining
values, ties broken by inequality degree, copying the mask list for
each guess.  Every puzzle has a unique solution, so the first
complete grid found is the answer.
"""

import os
import sys

# Mask tables: masks hold at most 8 bits (N <= 8).
POPCOUNT = [i.bit_count() for i in range(256)]
SMALLEST = [(i & -i).bit_length() if i else 0 for i in range(256)]
LARGEST = [i.bit_length() for i in range(256)]

# Per-size tables (peers, units, bounds) are shared across the batch.
_size_cache = {}


def tables_for(n):
    tables = _size_cache.get(n)
    if tables is None:
        peers = []
        for r in range(n):
            for c in range(n):
                peers.append(tuple(
                    [r * n + cc for cc in range(n) if cc != c]
                    + [rr * n + c for rr in range(n) if rr != r]
                ))
        units = [tuple(r * n + c for c in range(n)) for r in range(n)]
        units += [tuple(r * n + c for r in range(n)) for c in range(n)]
        # Dirty-unit bits for each cell: its row bit and column bit.
        unit_bits = [
            (1 << r) | (1 << (n + c)) for r in range(n) for c in range(n)
        ]
        full = (1 << n) - 1
        # below[v]: values < v; above[v]: values > v (v is 1-based).
        below = [0] + [(1 << (v - 1)) - 1 for v in range(1, n + 2)]
        above = [0] + [full ^ ((1 << v) - 1) for v in range(1, n + 2)]
        tables = (peers, units, unit_bits, below, above)
        _size_cache[n] = tables
    return tables


def solve_puzzle(n, k, givens, numbers, pos):
    """Solve one puzzle; inequalities are read from numbers[pos:]."""
    peers, units, unit_bits, below, above = tables_for(n)
    full = (1 << n) - 1
    domains = [full] * (n * n)
    smaller = [[] for _ in range(n * n)]  # cells that must be < cell
    larger = [[] for _ in range(n * n)]  # cells that must be > cell
    degree = [0] * (n * n)
    stack = []
    queued = bytearray(n * n)
    for cell, value in enumerate(givens):
        if value:
            domains[cell] = 1 << (value - 1)
            stack.append(cell)
            queued[cell] = 1
    for _ in range(k):
        a = numbers[pos] * n + numbers[pos + 1]
        b = numbers[pos + 2] * n + numbers[pos + 3]
        pos += 4
        larger[a].append(b)
        smaller[b].append(a)
        degree[a] += 1
        degree[b] += 1
        if not queued[a]:
            queued[a] = 1
            stack.append(a)
        if not queued[b]:
            queued[b] = 1
            stack.append(b)

    def propagate(dom, stack):
        """Push every shrink's consequences; return dirty units or -1."""
        dirty = 0
        while stack:
            cell = stack.pop()
            mask = dom[cell]
            if mask & (mask - 1) == 0:
                # Singleton: its value leaves the row and column.
                for peer in peers[cell]:
                    peer_mask = dom[peer]
                    if peer_mask & mask:
                        new_mask = peer_mask & ~mask
                        if new_mask == 0:
                            return -1
                        dom[peer] = new_mask
                        dirty |= unit_bits[peer]
                        stack.append(peer)
            # cell < other: other stays above cell's smallest value.
            keep = above[SMALLEST[mask]]
            for other in larger[cell]:
                other_mask = dom[other]
                trimmed = other_mask & keep
                if trimmed != other_mask:
                    if trimmed == 0:
                        return -1
                    dom[other] = trimmed
                    dirty |= unit_bits[other]
                    stack.append(other)
            # other < cell: other stays below cell's largest value.
            keep = below[LARGEST[mask]]
            for other in smaller[cell]:
                other_mask = dom[other]
                trimmed = other_mask & keep
                if trimmed != other_mask:
                    if trimmed == 0:
                        return -1
                    dom[other] = trimmed
                    dirty |= unit_bits[other]
                    stack.append(other)
        return dirty

    def settle(dom, dirty):
        """Alternate hidden-single scans and propagation to a fixpoint."""
        while dirty:
            assigned = []
            scan = dirty
            dirty = 0
            while scan:
                unit_bit = scan & -scan
                scan ^= unit_bit
                unit = units[unit_bit.bit_length() - 1]
                seen_once = 0
                seen_twice = 0
                for cell in unit:
                    mask = dom[cell]
                    seen_twice |= seen_once & mask
                    seen_once |= mask
                if seen_once != full:
                    return False  # some value fits nowhere in this unit
                singles = seen_once & ~seen_twice
                if singles:
                    for cell in unit:
                        hit = dom[cell] & singles
                        if hit and dom[cell] != hit:
                            # Place the hidden single (lowest if a cell
                            # somehow holds two; the rescan then fails).
                            dom[cell] = hit & -hit
                            assigned.append(cell)
                            dirty |= unit_bits[cell]
            if assigned:
                more = propagate(dom, assigned)
                if more < 0:
                    return False
                dirty |= more
        return True

    def search(dom):
        best = -1
        best_count = 99
        best_degree = -1
        for cell, mask in enumerate(dom):
            count = POPCOUNT[mask]
            if 1 < count < best_count or (
                count == best_count and degree[cell] > best_degree
            ):
                best = cell
                best_count = count
                best_degree = degree[cell]
        if best < 0:
            return dom
        mask = dom[best]
        while mask:
            bit = mask & -mask
            mask ^= bit
            child = dom[:]
            child[best] = bit
            dirty = propagate(child, [best])
            if dirty >= 0 and settle(child, dirty | unit_bits[best]):
                solved = search(child)
                if solved is not None:
                    return solved
        return None

    dirty = propagate(domains, stack)
    if dirty < 0 or not settle(domains, (1 << (2 * n)) - 1):
        return domains, pos
    return search(domains), pos


def solve_batch(data):
    numbers = list(map(int, data.split()))
    pos = 1
    out_lines = []
    for _ in range(numbers[0]):
        n = numbers[pos]
        k = numbers[pos + 1]
        givens = numbers[pos + 2:pos + 2 + n * n]
        domains, pos = solve_puzzle(n, k, givens, numbers, pos + 2 + n * n)
        values = [LARGEST[mask] for mask in domains]
        for r in range(n):
            out_lines.append(" ".join(map(str, values[r * n:(r + 1) * n])))
    return "\n".join(out_lines) + "\n"


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if input_dir and output_dir:
        name = os.listdir(input_dir)[0]
        with open(os.path.join(input_dir, name), "rb") as handle:
            data = handle.read()
        result = solve_batch(data)
        out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
        with open(os.path.join(output_dir, out_name), "w") as handle:
            handle.write(result)
        return
    try:
        names = os.listdir("/input")
    except OSError:
        names = []
    if names:
        name = names[0]
        with open("/input/" + name, "rb") as handle:
            data = handle.read()
        result = solve_batch(data)
        out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
        with open("/output/" + out_name, "w") as handle:
            handle.write(result)
        return
    sys.stdout.write(solve_batch(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
