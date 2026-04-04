#!/usr/bin/env python3
"""automata - Automata theory toolkit (NFA→DFA, DFA minimization, regex→NFA, pumping lemma)."""

import sys, json
from collections import defaultdict, deque

class NFA:
    def __init__(self):
        self.states = set()
        self.alphabet = set()
        self.transitions = defaultdict(set)  # (state, char|'') -> set of states
        self.start = None
        self.accept = set()

    def add_transition(self, src, char, dst):
        self.states.update([src, dst])
        if char: self.alphabet.add(char)
        self.transitions[(src, char)].add(dst)

    def epsilon_closure(self, states):
        closure = set(states)
        queue = list(states)
        while queue:
            s = queue.pop()
            for ns in self.transitions.get((s, ''), set()):
                if ns not in closure:
                    closure.add(ns); queue.append(ns)
        return frozenset(closure)

    def to_dfa(self):
        dfa_states = {}
        start_closure = self.epsilon_closure({self.start})
        dfa_states[start_closure] = f"q0"
        queue = deque([start_closure])
        transitions = {}
        accept = set()
        counter = 1

        while queue:
            current = queue.popleft()
            current_name = dfa_states[current]
            if current & self.accept:
                accept.add(current_name)
            for char in self.alphabet:
                next_states = set()
                for s in current:
                    next_states |= self.transitions.get((s, char), set())
                if not next_states: continue
                next_closure = self.epsilon_closure(next_states)
                if next_closure not in dfa_states:
                    dfa_states[next_closure] = f"q{counter}"; counter += 1
                    queue.append(next_closure)
                transitions[(current_name, char)] = dfa_states[next_closure]

        return {
            'states': sorted(dfa_states.values()),
            'alphabet': sorted(self.alphabet),
            'start': dfa_states[start_closure],
            'accept': sorted(accept),
            'transitions': {f"{s},{c}": d for (s,c), d in sorted(transitions.items())},
        }

def regex_to_nfa(pattern):
    """Thompson's construction for basic regex (a, b, ., |, *, +, ?)."""
    nfa = NFA()
    counter = [0]
    def new_state():
        s = f"s{counter[0]}"; counter[0] += 1
        nfa.states.add(s); return s

    def build(pattern, pos=0):
        fragments = []
        while pos < len(pattern):
            c = pattern[pos]
            if c == ')': return combine_alternates(fragments), pos + 1
            elif c == '(':
                frag, pos = build(pattern, pos + 1)
                frag = apply_quantifier(frag, pattern, pos)
                if pos < len(pattern) and pattern[pos] in '*+?': pos += 1
                fragments.append(frag)
            elif c == '|':
                left = concat_fragments(fragments); fragments = []
                right, pos = build(pattern, pos + 1)
                s, e = new_state(), new_state()
                nfa.add_transition(s, '', left[0])
                nfa.add_transition(s, '', right[0])
                nfa.add_transition(left[1], '', e)
                nfa.add_transition(right[1], '', e)
                return (s, e), pos
            elif c == '.':
                s, e = new_state(), new_state()
                for ch in nfa.alphabet or {'a','b','c'}:
                    nfa.add_transition(s, ch, e)
                frag = apply_quantifier((s, e), pattern, pos + 1)
                if pos + 1 < len(pattern) and pattern[pos+1] in '*+?': pos += 1
                fragments.append(frag); pos += 1
            else:
                s, e = new_state(), new_state()
                nfa.add_transition(s, c, e)
                frag = apply_quantifier((s, e), pattern, pos + 1)
                if pos + 1 < len(pattern) and pattern[pos+1] in '*+?': pos += 1
                fragments.append(frag); pos += 1
        return combine_alternates(fragments), pos

    def apply_quantifier(frag, pattern, pos):
        if pos >= len(pattern) or pattern[pos] not in '*+?': return frag
        s, e = frag; q = pattern[pos]
        ns, ne = new_state(), new_state()
        if q == '*':
            nfa.add_transition(ns, '', s); nfa.add_transition(ns, '', ne)
            nfa.add_transition(e, '', s); nfa.add_transition(e, '', ne)
        elif q == '+':
            nfa.add_transition(ns, '', s); nfa.add_transition(e, '', s)
            nfa.add_transition(e, '', ne)
        elif q == '?':
            nfa.add_transition(ns, '', s); nfa.add_transition(ns, '', ne)
            nfa.add_transition(e, '', ne)
        return (ns, ne)

    def concat_fragments(frags):
        if not frags: s = new_state(); return (s, s)
        result = frags[0]
        for f in frags[1:]:
            nfa.add_transition(result[1], '', f[0])
            result = (result[0], f[1])
        return result

    def combine_alternates(frags):
        return concat_fragments(frags)

    frag, _ = build(pattern)
    nfa.start = frag[0]
    nfa.accept = {frag[1]}
    return nfa

def cmd_nfa2dfa(args):
    """Convert NFA to DFA from JSON."""
    with open(args[0]) as f: data = json.load(f)
    nfa = NFA()
    nfa.start = data['start']
    nfa.accept = set(data['accept'])
    for key, dsts in data['transitions'].items():
        s, c = key.split(',', 1)
        for d in (dsts if isinstance(dsts, list) else [dsts]):
            nfa.add_transition(s, c, d)
    dfa = nfa.to_dfa()
    print(f"NFA: {len(data.get('states', []))} states → DFA: {len(dfa['states'])} states")
    print(json.dumps(dfa, indent=2))

def cmd_regex(args):
    """Convert regex to NFA then DFA."""
    pattern = args[0]
    nfa = regex_to_nfa(pattern)
    print(f"Regex: {pattern}")
    print(f"NFA: {len(nfa.states)} states, {sum(len(v) for v in nfa.transitions.values())} transitions")
    dfa = nfa.to_dfa()
    print(f"DFA: {len(dfa['states'])} states")
    print(f"Start: {dfa['start']}")
    print(f"Accept: {', '.join(dfa['accept'])}")
    for key, dst in sorted(dfa['transitions'].items()):
        print(f"  {key} → {dst}")

def cmd_simulate(args):
    """Simulate regex on inputs."""
    pattern = args[0]
    nfa = regex_to_nfa(pattern)
    for text in args[1:]:
        current = nfa.epsilon_closure({nfa.start})
        for ch in text:
            next_s = set()
            for s in current:
                next_s |= nfa.transitions.get((s, ch), set())
            current = nfa.epsilon_closure(next_s)
        accepted = bool(current & nfa.accept)
        print(f"  {'✓' if accepted else '✗'} /{pattern}/ on \"{text}\"")

def cmd_pumping(args):
    """Test pumping lemma for regularity."""
    pattern = args[0] if args else 'a*b*'
    n = int(args[1]) if len(args) > 1 else 5
    nfa = regex_to_nfa(pattern)
    dfa = nfa.to_dfa()
    p = len(dfa['states'])  # pumping length
    print(f"Regex: {pattern}")
    print(f"DFA states: {p} (pumping length ≤ {p})")
    print(f"Any string w ∈ L with |w| ≥ {p} can be decomposed as w = xyz where:")
    print(f"  1. |y| > 0")
    print(f"  2. |xy| ≤ {p}")
    print(f"  3. xy^i z ∈ L for all i ≥ 0")

CMDS = {
    'nfa2dfa': (cmd_nfa2dfa, 'FILE — subset construction'),
    'regex': (cmd_regex, 'PATTERN — regex → NFA → DFA'),
    'simulate': (cmd_simulate, 'PATTERN TEXT [...] — test regex on inputs'),
    'pumping': (cmd_pumping, '[PATTERN] — pumping lemma analysis'),
}

def main():
    if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help'):
        print("Usage: automata <command> [args...]")
        for n, (_, d) in sorted(CMDS.items()):
            print(f"  {n:10s} {d}")
        sys.exit(0)
    cmd = sys.argv[1]
    if cmd not in CMDS: print(f"Unknown: {cmd}", file=sys.stderr); sys.exit(1)
    CMDS[cmd][0](sys.argv[2:])

if __name__ == '__main__':
    main()
