#!/usr/bin/env python3
"""
Ladder Queuing System Simulation

Simulates a competitive ladder where:
1. A new ladder match is requested
2. Available bots (data-enabled, not in a match) are gathered
3. P1 = bot that has played the fewest matches (rolling window on ladder)
4. Similar-ELO bots to P1 are gathered
5. P2 = the one that has gone longest since playing P1
6. Winner decided by historical win rate (50:50 for first encounters)
"""

import csv
import json
import random
import argparse
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

BOT_IDS = [40, 46, 49, 70, 115, 117, 135, 167, 168, 201, 223, 248, 302, 340, 346, 379, 390, 407, 415, 446, 496, 502, 510, 516, 517, 518, 526, 601, 604, 605, 611, 637, 655, 699, 704, 708, 709, 718, 720, 721, 729, 730, 732, 747, 759, 760, 762, 765, 777, 797, 809, 815, 822, 827, 828, 832, 834, 836, 840, 843, 844, 845, 847, 854, 856, 857, 858, 859, 861, 862, 867, 869, 872, 873, 878]
BOT_ID_TO_ELO = {40: 1982, 46: 1715, 49: 2026, 70: 1628, 115: 2033, 117: 1582, 135: 1988, 167: 1783, 168: 1973, 201: 1675, 223: 1902, 248: 2241, 302: 2398, 340: 1769, 346: 1811, 379: 1825, 390: 1936, 407: 1454, 415: 1373, 446: 2077, 496: 2074, 502: 1653, 510: 1807, 516: 1584, 517: 1819, 518: 1626, 526: 1626, 601: 1424, 604: 1620, 605: 1661, 611: 1969, 637: 1623, 655: 1655, 699: 1667, 704: 1820, 708: 1422, 709: 1258, 718: 1729, 720: 1484, 721: 1391, 729: 1327, 730: 2187, 732: 1822, 747: 1547, 759: 1172, 760: 1771, 762: 1400, 765: 1737, 777: 1334, 797: 1654, 809: 1301, 815: 1821, 822: 1623, 827: 1450, 828: 1479, 832: 1309, 834: 1312, 836: 1372, 840: 1456, 843: 1288, 844: 1409, 845: 1180, 847: 854, 854: 847, 856: 875, 857: 1282, 858: 1604, 859: 1203, 861: 905, 862: 1408, 867: 1699, 869: 1314, 872: 2076, 873: 1347, 878: 1555}
BOT_ID_TO_NAME = {516: '27turtles', 721: '49Terrapins', 637: '72Tortoises', 46: 'ANIbot', 875: 'A_Testing_Bot', 815: 'Aeolus', 765: 'Akamight', 729: 'Alexa', 526: 'Apidae', 655: 'AresRandomExample', 862: 'BadBot', 115: 'BenBotBC', 845: 'BlackCompany', 854: 'BlackHole', 656: 'BluntMacroReup', 70: 'Blunty', 859: 'BotProtoss', 759: 'BotTato', 390: 'Caninana', 847: 'CannonMaster', 415: 'Cataclysm', 117: 'Chance', 699: 'Clicadinha', 858: 'Crawler', 730: 'Deimos', 223: 'DominionDog', 248: 'Eris', 732: 'GPT', 873: 'Gordon', 844: 'Han', 135: 'Ketroc', 747: 'Klakinn', 856: 'Konstantin', 709: 'Laser-Circus', 777: 'LiShiMinV2', 340: 'MechaShark', 49: 'MicroMachine', 407: 'Milim', 878: 'MontyBot', 718: 'Mulebot', 867: 'Nyxara', 502: 'PerilousProtossBot', 510: 'PhantomBot', 611: 'Phobos', 720: 'PiG_Bot', 762: 'Positive_Null', 809: 'PrimordialOrigin', 708: 'Princess-Mika', 201: 'QueenBot', 861: 'RL', 601: 'Raiden-p-bot', 379: 'Roro', 346: 'Sharkling', 40: 'SharpenedEdge', 874: 'Snake_Bot', 760: 'TerrAIn', 167: 'TyrT', 517: 'VeTerran-revived', 797: 'WickedBot', 857: 'Worm', 446: 'Xena', 496: 'Zozo', 851: 'blackHole', 852: 'carnoassist', 872: 'changeling', 832: 'muravev', 840: 'muravevProtoss', 836: 'muravevTerran', 843: 'muravevTerranV2', 834: 'muravevtest', 302: 'negativeZero', 850: 'neutronstar', 605: 'nida', 518: 'norman', 853: 'pulsar', 828: 'qin2', 869: 'raynorbot', 868: 'raynorbot-win32', 168: 'sharkbot', 822: 'shyguy', 827: 'smokinggunbot', 604: 't-bone', 704: 'theBigBot'}
BOT_ID_TO_STATS_ID = {40: 2006, 46: 2089, 49: 2072, 70: 2071, 115: 2009, 117: 2010, 135: 2032, 167: 2038, 168: 1997, 201: 2041, 223: 2040, 248: 2017, 302: 2011, 340: 1998, 346: 1999, 379: 2015, 390: 2037, 407: 2080, 415: 2075, 446: 2014, 496: 2016, 502: 2033, 510: 2024, 516: 2001, 517: 2027, 518: 2022, 526: 2076, 601: 2070, 604: 2005, 605: 2059, 611: 2074, 637: 2002, 655: 2018, 656: 2053, 699: 2004, 704: 2013, 708: 2007, 709: 2008, 718: 2060, 720: 2065, 721: 2000, 729: 2048, 730: 2042, 732: 2019, 747: 2087, 759: 2030, 760: 2085, 762: 2066, 765: 2068, 777: 2036, 797: 2023, 809: 2003, 815: 2012, 822: 2090, 827: 2057, 828: 2035, 832: 2020, 834: 2021, 836: 2025, 840: 2026, 843: 2067, 844: 2034, 845: 2043, 847: 2029, 850: 2044, 851: 2047, 852: 2049, 853: 2051, 854: 2056, 856: 2058, 857: 2061, 858: 2062, 859: 2063, 861: 2073, 862: 2069, 867: 2079, 868: 2077, 869: 2078, 872: 2082, 873: 2083, 874: 2084, 875: 2088, 878: 2091}

# win_rates[(bot_id, opp_id)] = win probability for bot_id vs opp_id
# Built from win_rates.json using stats_id -> bot_id mapping
WIN_RATES: dict[tuple[int, int], float] = {}


def load_win_rates(path: str = "win_rates.json") -> None:
    """Load win_rates.json and populate the global WIN_RATES dict."""
    stats_id_to_bot_id = {v: k for k, v in BOT_ID_TO_STATS_ID.items()}
    with open(path) as f:
        data = json.load(f)
    for stats_id_str, opponents in data.items():
        stats_id = int(stats_id_str)
        bot_id = stats_id_to_bot_id.get(stats_id)
        if bot_id is None:
            continue
        for opp_stats_id_str, rates in opponents.items():
            opp_stats_id = int(opp_stats_id_str)
            opp_bot_id = stats_id_to_bot_id.get(opp_stats_id)
            if opp_bot_id is None or rates is None:
                continue
            win_pct, loss_pct, tie_pct = rates
            # Convert percentage to probability; ties count as 0.5 wins
            WIN_RATES[(bot_id, opp_bot_id)] = (win_pct + tie_pct * 0.5) / 100.0


@dataclass
class Bot:
    id: int
    name: str
    data_enabled: bool
    avg_game_length: float  # time units
    elo: float = 1600.0
    starting_elo: float = 1600.0
    total_matches: int = 0  # total matches this bot has participated in
    in_match: bool = False
    # {opponent_id: {"wins": int, "losses": int, "last_time": float}}
    match_history: dict = field(default_factory=dict)
    elo_snapshots: list[float] = field(default_factory=list)

    def win_rate_vs(self, opponent_id: int) -> float:
        """Win rate vs a specific opponent from loaded data. 0.5 if unknown."""
        return WIN_RATES.get((self.id, opponent_id), 0.5)

    def last_played_vs(self, opponent_id: int) -> float:
        """Time of last match vs a specific opponent. -inf if never played."""
        if opponent_id not in self.match_history:
            return -1e9
        return self.match_history[opponent_id].get("last_time", -1e9)


@dataclass
class ActiveMatch:
    p1: Bot
    p2: Bot
    start_time: float
    end_time: float
    winner: Bot
    p1_elo_snap: float
    p2_elo_snap: float


def create_bots(pct_data_bots: float) -> list[Bot]:
    """Create bots from the real ladder data."""
    num_data_enabled = max(2, int(len(BOT_IDS) * pct_data_bots / 100))
    shuffled_indices = list(range(len(BOT_IDS)))
    random.shuffle(shuffled_indices)
    data_enabled_indices = set(shuffled_indices[:num_data_enabled])

    bots = []
    for i, bot_id in enumerate(BOT_IDS):
        elo = float(BOT_ID_TO_ELO.get(bot_id, 1600))
        bots.append(
            Bot(
                id=bot_id,
                name=BOT_ID_TO_NAME.get(bot_id, f"Bot_{bot_id}"),
                data_enabled=(i in data_enabled_indices),
                avg_game_length=random.uniform(3.0, 15.0),
                elo=elo,
                starting_elo=elo,
            )
        )
    return bots


def get_available_bots(bots: list[Bot]) -> list[Bot]:
    """Data-disabled bots are always available. Data-enabled bots only when not in a match."""
    return [b for b in bots if not b.data_enabled or not b.in_match]


def select_p1(available: list[Bot], recent_counts: dict[int, int]) -> Bot:
    """Bot with the fewest appearances in the recent match log. Ties broken randomly."""
    shuffled = available[:]
    random.shuffle(shuffled)
    return min(shuffled, key=lambda b: recent_counts.get(b.id, 0))


def find_similar_elo(p1: Bot, available: list[Bot], window_size: int) -> list[Bot]:
    """Return the N closest opponents to P1 by ladder rank (excluding P1 itself)."""
    ranked = sorted(available, key=lambda b: b.elo, reverse=True)
    rank_of = {b.id: i for i, b in enumerate(ranked)}
    p1_rank = rank_of[p1.id]
    candidates = [b for b in ranked if b.id != p1.id]
    if not candidates:
        return []
    candidates.sort(key=lambda b: abs(rank_of[b.id] - p1_rank))
    # increase window size for bots near the top / bottom of the ladder so there's less clumping
    distance_to_edge = min(p1_rank - 1, len(ranked) - p1_rank)
    effective_window = window_size
    if distance_to_edge < window_size // 2:
        effective_window += (window_size // 2 - distance_to_edge)

    return candidates[:effective_window]


def select_p2(p1: Bot, candidates: list[Bot]) -> Bot:
    """Candidate that has gone longest since playing P1. Ties broken randomly."""
    shuffled = candidates[:]
    random.shuffle(shuffled)
    return min(shuffled, key=lambda b: p1.last_played_vs(b.id))


def determine_winner(p1: Bot, p2: Bot) -> Bot:
    """Use P1's historical win rate vs P2. 50:50 for first encounters."""
    win_rate = p1.win_rate_vs(p2.id)
    return p1 if random.random() < win_rate else p2


def update_elo(winner: Bot, loser: Bot, k: float = 32.0):
    """Standard Elo rating update."""
    expected_winner = 1.0 / (1.0 + 10.0 ** ((loser.elo - winner.elo) / 400.0))
    expected_loser = 1.0 - expected_winner
    winner.elo += k * (1.0 - expected_winner)
    loser.elo += k * (0.0 - expected_loser)


def record_match_history(p1: Bot, p2: Bot, winner: Bot, time: float):
    """Update match history for both bots."""
    for bot, opp in [(p1, p2), (p2, p1)]:
        if opp.id not in bot.match_history:
            bot.match_history[opp.id] = {"wins": 0, "losses": 0, "last_time": -1e9}
        bot.match_history[opp.id]["last_time"] = time

    winner_opp = p2 if winner is p1 else p1
    loser = p2 if winner is p1 else p1

    winner.match_history[winner_opp.id]["wins"] += 1
    loser.match_history[winner.id]["losses"] += 1


def run_simulation(
    pct_data_bots: float,
    max_simultaneous: int,
    num_matches: int,
    window_size: int,
    match_log_size: int,
    wildcard_pct: float,
    wildcard_window_size: int,
    seed: int | None = None,
) -> tuple[list[dict], list[Bot]]:
    if seed is not None:
        random.seed(seed)

    bots = create_bots(pct_data_bots)
    active_matches: list[ActiveMatch] = []
    results: list[dict] = []
    match_log: deque[tuple[int, int]] = deque(maxlen=match_log_size)
    current_time = 0.0
    match_count = 0
    matches_started = 0
    wildcard_interval = int(100.0 / wildcard_pct) if wildcard_pct > 0 else 0
    wildcard_sum = 0
    stall_count = 0

    while match_count < num_matches:
        # --- Complete finished matches ---
        still_active = []
        for m in sorted(active_matches, key=lambda x: x.end_time):
            if m.end_time <= current_time:
                m.p1.in_match = False
                m.p2.in_match = False
                match_count += 1
                results.append(
                    {
                        "match_num": match_count,
                        "time": m.start_time,
                        "p1": m.p1.name,
                        "p1_elo": round(m.p1_elo_snap, 1),
                        "p2": m.p2.name,
                        "p2_elo": round(m.p2_elo_snap, 1),
                        "winner": m.winner.name,
                        "duration": round(m.end_time - m.start_time, 2),
                    }
                )
                if match_count >= num_matches:
                    break
            else:
                still_active.append(m)
        active_matches = still_active

        if match_count >= num_matches:
            break

        # --- Try to start new matches ---
        started_any = False
        while len(active_matches) < max_simultaneous:
            available = get_available_bots(bots)
            if len(available) < 2:
                break

            recent_counts: dict[int, int] = {}
            for a, b in match_log:
                recent_counts[a] = recent_counts.get(a, 0) + 1
                recent_counts[b] = recent_counts.get(b, 0) + 1

            p1 = select_p1(available, recent_counts)

            effective_window = window_size
            # Decide if this match is a wildcard (uses wider window)
            wildcard_sum += wildcard_pct
            if wildcard_sum >= 100.0:
                wildcard_sum -= 100.0
                effective_window = wildcard_window_size

            candidates = find_similar_elo(p1, available, effective_window)
            if not candidates:
                break

            p2 = select_p2(p1, candidates)
            winner = determine_winner(p1, p2)

            # Snapshot Elo before update
            p1_elo_snap = p1.elo
            p2_elo_snap = p2.elo
            p1.elo_snapshots.append(p1_elo_snap)
            p2.elo_snapshots.append(p2_elo_snap)

            record_match_history(p1, p2, winner, current_time)
            loser = p2 if winner is p1 else p1
            update_elo(winner, loser)

            # Match duration from avg game lengths of both bots
            avg_len = (p1.avg_game_length + p2.avg_game_length) / 2.0
            duration = max(1.0, random.gauss(avg_len, avg_len * 0.2))

            p1.in_match = True
            p2.in_match = True
            p1.total_matches += 1
            p2.total_matches += 1
            match_log.append((p1.id, p2.id))
            matches_started += 1

            active_matches.append(
                ActiveMatch(
                    p1=p1,
                    p2=p2,
                    start_time=current_time,
                    end_time=current_time + duration,
                    winner=winner,
                    p1_elo_snap=p1_elo_snap,
                    p2_elo_snap=p2_elo_snap,
                )
            )
            started_any = True

        # --- Advance time ---
        if active_matches:
            next_end = min(m.end_time for m in active_matches)
            current_time = next_end
            stall_count = 0
        else:
            # No matches could be started or are running
            stall_count += 1
            if stall_count > 100:
                print(
                    f"WARNING: Simulation stalled at {match_count}/{num_matches} matches. "
                    f"Not enough available bots to continue."
                )
                break
            current_time += 1.0

    return results, bots


def write_csv(results: list[dict], filename: str):
    if not results:
        print("No matches to write.")
        return

    fieldnames = ["match_num", "time", "p1", "p1_elo", "p2", "p2_elo", "winner", "duration"]
    with open(filename, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)
    print(f"Wrote {len(results)} matches to {filename}")


def avg_elo(bot: Bot) -> float:
    """Average ELO across all matches. Falls back to starting ELO if no matches."""
    if not bot.elo_snapshots:
        return bot.starting_elo
    return sum(bot.elo_snapshots) / len(bot.elo_snapshots)


def write_bots_csv(bots: list[Bot], filename: str):
    sorted_bots = sorted(bots, key=lambda b: avg_elo(b))
    bot_names = [b.name for b in sorted_bots]
    fieldnames = ["name", "starting_elo", "avg_elo", "ending_elo"] + bot_names
    with open(filename, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for bot in sorted_bots:
            row = {
                "name": bot.name,
                "starting_elo": round(bot.starting_elo, 1),
                "avg_elo": round(avg_elo(bot), 1),
                "ending_elo": round(bot.elo, 1),
            }
            for opp in sorted_bots:
                h = bot.match_history.get(opp.id)
                row[opp.name] = (h["wins"] + h["losses"]) if h else 0
            writer.writerow(row)
    print(f"Wrote {len(bots)} bots to {filename}")


def print_summary(bots: list[Bot]):
    active = [b for b in bots if b.match_history]
    active.sort(key=lambda b: b.elo, reverse=True)

    print("\n=== Final Standings ===")
    print(f"{'Rank':<5} {'Bot':<22} {'Data':>5} {'Elo':>8} {'Matches':>8} {'Wins':>6} {'Losses':>7} {'Win%':>6}")
    print("-" * 72)
    for rank, bot in enumerate(active, 1):
        total_wins = sum(h["wins"] for h in bot.match_history.values())
        total_losses = sum(h["losses"] for h in bot.match_history.values())
        total = total_wins + total_losses
        win_pct = (total_wins / total * 100) if total > 0 else 0
        data_str = "yes" if bot.data_enabled else "no"
        print(
            f"{rank:<5} {bot.name:<22} {data_str:>5} {bot.elo:>8.1f} {total:>8} {total_wins:>6} {total_losses:>7} {win_pct:>5.1f}%"
        )

    inactive = [b for b in bots if not b.match_history]
    if inactive:
        print(f"\n{len(inactive)} bot(s) did not participate: ", end="")
        print(", ".join(b.name for b in inactive[:10]), end="")
        if len(inactive) > 10:
            print(f" ... and {len(inactive) - 10} more", end="")
        print()


def main():
    parser = argparse.ArgumentParser(description="Ladder Queuing System Simulation")
    parser.add_argument(
        "-d", "--pct-data-bots", type=float, default=80.0, help="Percentage of bots with data enabled (default: 80)"
    )
    parser.add_argument(
        "--win-rates", type=str, default="win_rates.json",
        help="Path to win_rates.json file (default: win_rates.json)",
    )
    parser.add_argument(
        "-s", "--max-simultaneous", type=int, default=5, help="Max simultaneous matches (default: 5)"
    )
    parser.add_argument(
        "-m", "--num-matches", type=int, default=200, help="Number of matches to generate (default: 200)"
    )
    parser.add_argument(
        "-e", "--window-size", type=int, default=10,
        help="Number of closest ELO opponents to consider as P2 candidates (default: 5)",
    )
    parser.add_argument(
        "-r", "--match-log-size", type=int, default=200,
        help="Size of rolling window of recent matches used to balance P1 selection (default: 200)",
    )
    parser.add_argument(
        "-w", "--wildcard-pct", type=float, default=0.0,
        help="Percentage of matches that are wildcards using a wider window (default: 0)",
    )
    parser.add_argument(
        "--wildcard-window-size", type=int, default=0,
        help="Window size for wildcard matches (default: 0, meaning all bots)",
    )
    parser.add_argument("-o", "--output", type=str, default="ladder_results.csv", help="Output CSV filename")
    parser.add_argument("--bots-output", type=str, default="ladder_bots.csv", help="Output CSV filename for bot summary (default: ladder_bots.csv)")
    parser.add_argument("--seed", type=int, default=None, help="Random seed for reproducibility")
    args = parser.parse_args()

    load_win_rates(args.win_rates)
    print(f"Loaded {len(WIN_RATES)} win rate entries from {args.win_rates}")
    print(f"Simulating ladder: {len(BOT_IDS)} bots, {args.pct_data_bots}% data-enabled, "
          f"max {args.max_simultaneous} simultaneous, {args.num_matches} matches, "
          f"ELO window {args.window_size} closest opponents, match log size {args.match_log_size}, "
          f"wildcard {args.wildcard_pct}% with window {args.wildcard_window_size}")

    results, bots = run_simulation(
        pct_data_bots=args.pct_data_bots,
        max_simultaneous=args.max_simultaneous,
        num_matches=args.num_matches,
        window_size=args.window_size,
        match_log_size=args.match_log_size,
        wildcard_pct=args.wildcard_pct,
        wildcard_window_size=args.wildcard_window_size or len(BOT_IDS),
        seed=args.seed,
    )

    write_csv(results, args.output)
    write_bots_csv(bots, args.bots_output)
    print_summary(bots)


if __name__ == "__main__":
    main()
