#!/usr/bin/env python3
"""Cellular automata (1D and 2D). Zero dependencies."""
import sys

def rule_1d(rule_num, width=80, steps=40, init=None):
    if init is None:
        state = [0]*width
        state[width//2] = 1
    else:
        state = list(init)
    lines = [state[:]]
    for _ in range(steps):
        new = [0]*width
        for i in range(width):
            l = state[(i-1) % width]
            c = state[i]
            r = state[(i+1) % width]
            pattern = (l << 2) | (c << 1) | r
            new[i] = (rule_num >> pattern) & 1
        state = new
        lines.append(state[:])
    return lines

def game_of_life(grid, steps=1):
    h, w = len(grid), len(grid[0])
    for _ in range(steps):
        new = [[0]*w for _ in range(h)]
        for y in range(h):
            for x in range(w):
                n = sum(grid[(y+dy)%h][(x+dx)%w]
                       for dy in (-1,0,1) for dx in (-1,0,1) if (dy,dx) != (0,0))
                if grid[y][x]:
                    new[y][x] = 1 if n in (2,3) else 0
                else:
                    new[y][x] = 1 if n == 3 else 0
        grid = new
    return grid

def wireworld(grid, steps=1):
    h, w = len(grid), len(grid[0])
    # 0=empty, 1=head, 2=tail, 3=conductor
    for _ in range(steps):
        new = [[0]*w for _ in range(h)]
        for y in range(h):
            for x in range(w):
                c = grid[y][x]
                if c == 0: new[y][x] = 0
                elif c == 1: new[y][x] = 2
                elif c == 2: new[y][x] = 3
                elif c == 3:
                    heads = sum(1 for dy in (-1,0,1) for dx in (-1,0,1)
                               if (dy,dx)!=(0,0) and 0<=y+dy<h and 0<=x+dx<w and grid[y+dy][x+dx]==1)
                    new[y][x] = 1 if heads in (1,2) else 3
        grid = new
    return grid

def to_ascii_1d(lines, chars=" █"):
    return "\n".join("".join(chars[c] for c in row) for row in lines)

def to_ascii_2d(grid, chars=" █"):
    return "\n".join("".join(chars[min(c,len(chars)-1)] for c in row) for row in grid)

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="Cellular automata")
    p.add_argument("-r", "--rule", type=int, default=30)
    p.add_argument("-w", "--width", type=int, default=80)
    p.add_argument("-s", "--steps", type=int, default=40)
    args = p.parse_args()
    lines = rule_1d(args.rule, args.width, args.steps)
    print(to_ascii_1d(lines))
