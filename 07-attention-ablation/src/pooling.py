"""Count entries in the score matrix for a synthetic scalar grid."""


def pool(grid):
    means = []
    for row in grid:
        if not row or len(row) % 3:
            raise ValueError("incomplete horizontal group")
        for start in range(0, len(row), 3):
            means.append(sum(row[start:start+3]) / 3)
    return means


def matrices(queries, keys, values):
    shapes = [list(map(len, grid)) for grid in (queries, keys, values)]
    k, v = pool(keys), pool(values)
    if len(k) != len(v):
        raise ValueError("inconsistent reference count")
    if not shapes[0] or len(set(shapes[0])) != 1 or not shapes[0] == shapes[1] == shapes[2]:
        raise ValueError("Q, K and V need the same rectangular grid")
    positions = sum(shapes[0])
    return (positions, positions), (positions, len(k))


if __name__ == "__main__":
    grid = [range(i, i+6) for i in (0, 6, 12)]
    for rows, columns in matrices(grid, grid, grid):
        print(f"{rows} x {columns} = {rows * columns} scores")
