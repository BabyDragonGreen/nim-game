import time
from functools import reduce
from operator import xor

import streamlit as st


st.set_page_config(
    page_title="Nim Game — Coin Strategy",
    page_icon="🪙",
    layout="wide",
)

MODE_BOT = "Player vs Bot"
MODE_PVP = "Player vs Player"

HUMAN = "You"
BOT = "Bot"
PLAYER_1 = "Player 1"
PLAYER_2 = "Player 2"


# =========================
# Core Nim logic
# =========================
def nim_sum(piles):
    """Return the XOR / nim-sum of all pile sizes."""
    return reduce(xor, piles, 0)


def binary(value, width):
    """Return a fixed-width binary string."""
    return format(value, f"0{width}b")


def binary_width_for_piles(piles):
    """Return the display width needed for the binary table."""
    return max(1, max(piles + [nim_sum(piles)]).bit_length())


def nim_sum_binary(piles):
    """Return the current nim-sum in binary."""
    return binary(nim_sum(piles), binary_width_for_piles(piles))


def nim_sum_binary_with_override(piles, pile_index, new_value):
    """Return binary nim-sum after pretending one pile has a new value."""
    new_piles = piles[:]
    new_piles[pile_index] = new_value
    return nim_sum_binary(new_piles)


def best_bot_move(piles):
    """
    Normal-play Nim strategy: last coin wins.

    If nim-sum is nonzero, the bot reduces one pile so that the new nim-sum is 0.
    If nim-sum is already 0, the bot has no forced winning move, so it makes
    a simple legal move.
    """
    x = nim_sum(piles)

    if x != 0:
        for i, pile in enumerate(piles):
            target = pile ^ x
            if target < pile:
                remove = pile - target
                explanation = (
                    f"I changed Pile {i + 1} from {pile} to {target}, "
                    f"so the new nim-sum is {nim_sum_binary_with_override(piles, i, target)}."
                )
                return i, remove, explanation

    nonempty = [(i, pile) for i, pile in enumerate(piles) if pile > 0]
    i, _ = max(nonempty, key=lambda pair: pair[1])

    return i, 1, "The nim-sum was already 0, so I had no guaranteed winning move."


# =========================
# Session state
# =========================
def init_state():
    defaults = {
        "started": False,
        "active_game_mode": MODE_BOT,
        "setup_game_mode": MODE_BOT,
        "piles": [1, 2, 3],
        "turn": HUMAN,
        "winner": None,
        "log": [],
        "show_strategy": True,
        "bot_delay": 0.6,
        "starter_bot": HUMAN,
        "setup_num_piles": 3,
        "move_form_id": 0,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def reset_move_form():
    """Force the move dropdown/slider to reset after every move."""
    st.session_state.move_form_id += 1


def start_game(piles, game_mode):
    st.session_state.started = True
    st.session_state.active_game_mode = game_mode
    st.session_state.piles = piles[:]
    st.session_state.winner = None
    st.session_state.log = []

    if game_mode == MODE_BOT:
        st.session_state.turn = st.session_state.starter_bot
    else:
        st.session_state.turn = PLAYER_1

    reset_move_form()


def next_player_after(player):
    if st.session_state.active_game_mode == MODE_BOT:
        return BOT if player == HUMAN else HUMAN

    return PLAYER_2 if player == PLAYER_1 else PLAYER_1


def apply_move(player, pile_index, remove, explanation=""):
    piles = st.session_state.piles

    if pile_index is None:
        st.error("You need to choose a pile before removing coins.")
        return False

    if pile_index < 0 or pile_index >= len(piles):
        st.error("Invalid pile.")
        return False

    if remove < 1 or remove > piles[pile_index]:
        st.error("Invalid number of coins.")
        return False

    before = piles[pile_index]
    piles[pile_index] -= remove
    after = piles[pile_index]

    st.session_state.log.append(
        {
            "player": player,
            "pile": pile_index + 1,
            "removed": remove,
            "before": before,
            "after": after,
            "piles_after": piles[:],
            "nim_sum_after_binary": nim_sum_binary(piles),
            "explanation": explanation,
        }
    )

    if sum(piles) == 0:
        st.session_state.winner = player
        st.session_state.turn = None
    else:
        st.session_state.turn = next_player_after(player)

    reset_move_form()
    return True


def bot_turn_if_needed():
    if (
        st.session_state.started
        and st.session_state.active_game_mode == MODE_BOT
        and st.session_state.winner is None
        and st.session_state.turn == BOT
    ):
        with st.spinner("Bot is thinking with nim-sum..."):
            time.sleep(st.session_state.bot_delay)
            pile_index, remove, explanation = best_bot_move(st.session_state.piles)
            apply_move(BOT, pile_index, remove, explanation)
        st.rerun()


# =========================
# Styling and visuals
# =========================
def add_css():
    st.markdown(
        """
        <style>
        .title {
            font-size: 2.6rem;
            font-weight: 850;
            margin-bottom: 0.2rem;
        }

        .subtitle {
            color: #777;
            font-size: 1.05rem;
            margin-bottom: 1.2rem;
        }

        .pile-card {
            border: 1px solid rgba(0,0,0,0.12);
            border-radius: 22px;
            padding: 16px;
            min-height: 165px;
            background: linear-gradient(180deg, #fff8dc, #ffffff);
            box-shadow: 0 8px 22px rgba(0,0,0,0.06);
            margin-bottom: 14px;
            color: #111827;
        }

        .pile-title {
            font-size: 1.15rem;
            font-weight: 800;
            margin-bottom: 4px;
            color: #111827;
        }

        .pile-card p {
            color: #374151;
        }

        .coin {
            display: inline-block;
            font-size: 1.45rem;
            margin: 1px;
            animation: bounce 1.8s ease-in-out infinite;
        }

        .coin:nth-child(2n) {
            animation-delay: 0.15s;
        }

        .coin:nth-child(3n) {
            animation-delay: 0.3s;
        }

        @keyframes bounce {
            0%, 100% {
                transform: translateY(0);
            }
            50% {
                transform: translateY(-3px);
            }
        }

        .status {
            border-radius: 18px;
            padding: 14px 16px;
            background: #f1f7ff;
            border: 1px solid rgba(60,120,200,0.2);
            margin-bottom: 14px;
            color: #111827;
        }

        .coach-box {
            border-radius: 18px;
            padding: 14px 16px;
            background: #fbfbfb;
            border: 1px solid rgba(0,0,0,0.12);
            color: #111827;
            margin-bottom: 12px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def draw_pile(i, count):
    max_visible = 50
    visible = min(count, max_visible)

    coins = "".join("<span class='coin'>🪙</span>" for _ in range(visible))
    extra = "" if count <= max_visible else f"<p>+ {count - max_visible} more coins</p>"

    if count == 0:
        body = "<p><em>empty</em></p>"
    else:
        body = f"<div>{coins}</div>{extra}"

    st.markdown(
        f"""
        <div class="pile-card">
            <div class="pile-title">Pile {i + 1}</div>
            <p>{count} coin{"s" if count != 1 else ""}</p>
            {body}
        </div>
        """,
        unsafe_allow_html=True,
    )


def draw_all_piles():
    piles = st.session_state.piles

    for start in range(0, len(piles), 3):
        cols = st.columns(3)

        for offset, col in enumerate(cols):
            i = start + offset

            if i < len(piles):
                with col:
                    draw_pile(i, piles[i])


def strategy_coach():
    piles = st.session_state.piles
    x = nim_sum(piles)
    width = binary_width_for_piles(piles)
    x_binary = binary(x, width)

    st.subheader("Strategy coach")

    st.markdown(
        """
        <div class="coach-box">
            <b>How to read this:</b><br>
            Convert each pile size to binary, then XOR the columns.
            A nim-sum of all 0s means the current player is in a losing position
            if the opponent plays perfectly.
        </div>
        """,
        unsafe_allow_html=True,
    )

    lines = [
        "| Item | Coins | Binary |",
        "|---|---:|---:|",
    ]

    for i, pile in enumerate(piles):
        lines.append(f"| Pile {i + 1} | {pile} | `{binary(pile, width)}` |")

    lines.append(f"| **Nim-sum** |  | **`{x_binary}`** |")

    st.markdown("\n".join(lines))

    if st.session_state.winner is not None:
        st.write("The game is over.")
    elif x == 0:
        st.info(
            "This is a zero nim-sum position. The next player is losing if the opponent plays perfectly."
        )
    else:
        i, remove, _ = best_bot_move(piles)
        target = piles[i] - remove
        new_piles = piles[:]
        new_piles[i] = target

        st.success(
            f"Winning move: remove {remove} coin{'s' if remove != 1 else ''} "
            f"from Pile {i + 1}, leaving that pile with {target}. "
            f"That makes the nim-sum `{nim_sum_binary(new_piles)}`."
        )

    st.caption("Nim-sum means binary XOR: add each binary column mod 2, with no carrying.")


def pvp_info_box():
    st.subheader("Player vs player")

    st.info(
        "Strategy coach is hidden in this mode to keep the game fair. "
        "Player 1 and Player 2 take turns on the same device."
    )

    st.write(
        "The current nim-sum still appears at the top and in move history, "
        "so students can reflect on the strategy after each move."
    )


def player_icon(player):
    if player == BOT:
        return "🤖"
    if player == PLAYER_1:
        return "🧑‍🎓"
    if player == PLAYER_2:
        return "👨‍👩‍👧"
    return "🙂"


def move_history():
    st.subheader("Move history")

    if not st.session_state.log:
        st.caption("No moves yet.")
        return

    for move_number, move in enumerate(reversed(st.session_state.log), start=1):
        real_number = len(st.session_state.log) - move_number + 1
        icon = player_icon(move["player"])

        st.markdown(
            f"**Move {real_number}: {icon} {move['player']}** removed "
            f"**{move['removed']}** coin{'s' if move['removed'] != 1 else ''} "
            f"from **Pile {move['pile']}**. "
            f"Pile {move['pile']} went from {move['before']} to {move['after']}. "
            f"Nim-sum after move: `{move['nim_sum_after_binary']}`."
        )

        if (
            st.session_state.active_game_mode == MODE_BOT
            and move["explanation"]
            and st.session_state.show_strategy
        ):
            st.caption(move["explanation"])


# =========================
# Sidebar
# =========================
def sidebar_setup():
    with st.sidebar:
        st.header("Game setup")

        st.radio(
            "Game mode",
            [MODE_BOT, MODE_PVP],
            key="setup_game_mode",
        )

        num_piles = st.number_input(
            "Number of piles",
            min_value=1,
            max_value=8,
            step=1,
            key="setup_num_piles",
        )

        pile_values = []

        for i in range(num_piles):
            pile_key = f"setup_pile_{i}"

            if pile_key not in st.session_state:
                default_values = [1, 2, 3]
                st.session_state[pile_key] = (
                    default_values[i] if i < len(default_values) else i + 1
                )

            pile_values.append(
                st.number_input(
                    f"Coins in Pile {i + 1}",
                    min_value=0,
                    max_value=100,
                    step=1,
                    key=pile_key,
                )
            )

        if st.session_state.setup_game_mode == MODE_BOT:
            st.radio(
                "Who goes first?",
                [HUMAN, BOT],
                horizontal=True,
                key="starter_bot",
            )

            st.toggle(
                "Show strategy coach",
                key="show_strategy",
            )

            st.slider(
                "Bot delay",
                min_value=0.0,
                max_value=2.0,
                step=0.1,
                key="bot_delay",
            )
        else:
            st.write("**Who goes first?** Player 1")
            st.caption("Player 1 always starts in player vs player mode.")

        if st.button(
            "Start new game",
            type="primary",
            disabled=sum(pile_values) == 0,
            key="start_new_game_button",
        ):
            start_game(pile_values, st.session_state.setup_game_mode)
            st.rerun()

        st.divider()
        st.write("**Rule:** Remove coins from exactly one pile each turn.")
        st.write("The player who removes the last coin wins.")

        if sum(pile_values) == 0:
            st.warning("At least one pile needs coins.")


# =========================
# Main app
# =========================
def main():
    init_state()
    add_css()
    sidebar_setup()

    st.markdown("<div class='title'>🪙 Nim Game</div>", unsafe_allow_html=True)

    if st.session_state.started:
        subtitle = f"Mode: {st.session_state.active_game_mode}"
    else:
        subtitle = "Choose a game mode, set the piles, and start a new game."

    st.markdown(
        f"<div class='subtitle'>{subtitle}</div>",
        unsafe_allow_html=True,
    )

    if not st.session_state.started:
        st.info("Use the sidebar to set the piles, then click **Start new game**.")

        left, right = st.columns([1.1, 1])

        with left:
            st.subheader("How the game works")
            st.write(
                "On each turn, choose exactly one pile and remove one or more coins from it."
            )
            st.write("You cannot remove coins from multiple piles in one turn.")
            st.write("The player who removes the final coin wins.")

        with right:
            st.subheader("Teaching example")
            st.write("For piles `[1, 2, 3]`:")
            st.code("1 = 01\n2 = 10\n3 = 11\n--------\nXOR = 00", language="text")
            st.write(
                "So `[1, 2, 3]` is a losing position if the opponent plays perfectly."
            )

        return

    bot_turn_if_needed()

    if st.session_state.winner is not None:
        if st.session_state.active_game_mode == MODE_BOT:
            if st.session_state.winner == HUMAN:
                st.success("🎉 You win! You removed the last coin.")
            else:
                st.error("🤖 Bot wins! The bot removed the last coin.")
        else:
            st.success(f"🎉 {st.session_state.winner} wins! {st.session_state.winner} removed the last coin.")
    else:
        x = nim_sum(st.session_state.piles)
        x_binary = nim_sum_binary(st.session_state.piles)

        if st.session_state.turn == HUMAN:
            turn_message = "Your turn"
        else:
            turn_message = f"{st.session_state.turn}'s turn"

        position_type = "zero nim-sum" if x == 0 else "nonzero nim-sum"

        st.markdown(
            f"""
            <div class="status">
                <b>{turn_message}</b><br>
                Current nim-sum: <code>{x_binary}</code><br>
                Position type: <b>{position_type}</b>
            </div>
            """,
            unsafe_allow_html=True,
        )

    draw_all_piles()

    left, right = st.columns([1.05, 0.95])

    with left:
        if st.session_state.active_game_mode == MODE_BOT:
            st.subheader("Your move")
        else:
            st.subheader(f"{st.session_state.turn}'s move")

        if st.session_state.winner is not None:
            st.write("Start a new game from the sidebar to play again.")
        elif st.session_state.active_game_mode == MODE_BOT and st.session_state.turn == BOT:
            st.write("The bot is moving.")
        else:
            available = [
                i for i, pile in enumerate(st.session_state.piles) if pile > 0
            ]

            form_id = st.session_state.move_form_id

            chosen_index = st.selectbox(
                "Choose a pile",
                options=available,
                index=None,
                placeholder="Select a pile...",
                format_func=lambda i: f"Pile {i + 1} ({st.session_state.piles[i]} coins)",
                key=f"move_pile_selectbox_{form_id}",
            )

            if chosen_index is None:
                st.write("Coins to remove: choose a pile first.")

                if st.button("Remove coins", type="primary", key=f"remove_button_{form_id}"):
                    st.error("You need to choose a pile before removing coins.")
            else:
                max_remove = st.session_state.piles[chosen_index]

                if max_remove == 1:
                    remove = 1
                    st.write("Coins to remove: **1**")
                else:
                    remove = st.slider(
                        "Coins to remove",
                        min_value=1,
                        max_value=max_remove,
                        value=1,
                        step=1,
                        key=f"remove_slider_{form_id}",
                    )

                if st.button("Remove coins", type="primary", key=f"remove_button_{form_id}"):
                    apply_move(st.session_state.turn, chosen_index, remove)
                    st.rerun()

    with right:
        if st.session_state.active_game_mode == MODE_BOT:
            if st.session_state.show_strategy:
                strategy_coach()
            else:
                st.info(
                    "Strategy coach is hidden. Turn it on in the sidebar for teaching mode."
                )
        else:
            pvp_info_box()

    st.divider()
    move_history()


if __name__ == "__main__":
    main()