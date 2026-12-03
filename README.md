# The Arcade (CodeGeassProject)

A multiplayer game platform built for **ECE 3822 (Spring 2026, Temple University)** by Ibrahim Chatila, Ryan Miller, Nicholas Waller and Chuqi Zhang.
A Pygame launcher lets players log in, browse a game catalog, view leaderboards and match history, and join multiplayer games over TCP sockets.

## Architecture

```
Pygame client  <-->  Python platform services  <-->  Game servers (C++ / Python, one port per game)
(client/)            (platform_server/)                (game_server/, client/Games/*)
                     Chat server (chat_server.py, port 9000) shared by all games
```

Core constraint of the project: **custom data structures only** (no built-in lists/dicts in the platform code).

| Area | What's there |
|---|---|
| `data_structures/` | ArrayList, HashTable (separate chaining), CircularBuffer, Trie, AVL tree, MaxHeap, Node |
| `sorting/` | Mergesort (stable), Heapsort, plus benchmarks (`sorting_benchmark.png`, `range_benchmark.png`) |
| `platform_server/` | Accounts, leaderboards, match history (filter by game/outcome/date), game instance manager, CSV data ingester |
| `client/` | Pygame launcher: login, catalog, profile, leaderboard and match-history screens |
| `client/Games/` | Four team-member games (NPC dialog, baseball dash, chuqi-game, ryan-game) |
| `game_server/` | C++ game server (sessions, instance manager, networking) |
| `tests/` | 57 pytest tests covering the data structures and services |

## Run it locally

Requires Python 3.10+ and, for the C++ server, g++.

```bash
pip install -r requirements.txt

# run the tests
python -m pytest tests --ignore=tests/datastructure_benchmark.py

# start the launcher
python client/main.py

# optional: cross-game chat server (port 9000)
python chat_server.py

# optional: C++ game server (port 8080)
cd game_server && g++ -std=c++17 -pthread -o server *.cpp && ./server
```

Example multiplayer game (NPC dialog), in two terminals:

```bash
cd client/Games/npc-dialog
python game_server.py --port 8080
python main.py PlayerName --server localhost --port 8080
```

Point clients at another machine with `--server <host>` or the `GAME_SERVER_HOST` / `GAME_SERVER_PORT` environment variables used by the launcher.

## Team

- **Ibrahim Chatila**: data structures (Trie, CircularBuffer, Node), mergesort/heapsort and benchmarks, match history service, NPC dialog game and its server
- **Ryan Miller**: platform server and game instance manager, C++ game server, networking, chat integration, ryan-game
- **Chuqi Zhang**: Pygame client UI, chuqi-game
- **Nicholas Waller**: baseball dash game

(Adjust to match the actual commit history before publishing.)
