from automata import rule_1d, game_of_life, to_ascii_1d
lines = rule_1d(30, 20, 10)
assert len(lines) == 11
assert lines[0][10] == 1
# Blinker test
grid = [[0]*5 for _ in range(5)]
grid[2][1] = grid[2][2] = grid[2][3] = 1
g2 = game_of_life(grid, 1)
assert g2[1][2] == 1 and g2[3][2] == 1  # vertical
print("Automata tests passed")