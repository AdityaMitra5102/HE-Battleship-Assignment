"""This game is same as the other game in this directory/ repository. This one has a lower memory footprint
because it only encrypts the cells containing the ships. Not the whole board.

One-board Paillier equality demo. This is NOT a network-secure game.

Alice has a secret board with 5 ships. Bob holds the decryption key. An evaluator sees the
encrypted board and Bob's public guess, but never the secret key. It returns
only a freshly randomized, blinded encryption of the difference of the guess position.
"""

from __future__ import annotations

from math import gcd
from secrets import randbelow, SystemRandom
import random
from typing import List

from phe import paillier

from ui import get_input

BOARD_SIZE = 10
KEY_BITS = 3072
SHIP_SIZES = [5, 4, 3, 2, 2]
SHIP_ORIENTATIONS = ["H", "V"] 


def validate_index(index: tuple[int, int]) -> None:
    for p in index:
        if type(p) is not int or not 0 <= p < BOARD_SIZE:
            raise ValueError(f"Coordinate must be an integer from 0 to {BOARD_SIZE - 1}.")


def random_unit(n: int) -> int:
    """Uniformly sample from the invertible residues modulo n."""
    while True:
        r = randbelow(n - 1) + 1
        if gcd(r, n) == 1:
            return r


def encrypt_residue(public_key, m: int) -> int:
    """Raw encoding intentionally works over the entire plaintext ring."""
    return public_key.raw_encrypt(m % public_key.n, r_value=random_unit(public_key.n))

def flatten(pos: tuple[int, int]) -> int:
    r, c = pos
    flattened = r*(BOARD_SIZE)+c
    return flattened

def alice_encrypt_board(public_key, board: List[List[int]]) -> int:
    sparse_board = []

    for r in range(len(board)):
        for c in range(len(board[r])):
            if board[r][c] == 1:
                sparse_board.append(encrypt_residue(public_key, flatten((r,c))))
    
    return sparse_board

def alice_create_board() -> List[List[int]]:
    board = [[0] * 10 for _ in range(10)]
    for ship in SHIP_SIZES:
        ship_added = False
        while not ship_added:
            direction = random.choice(SHIP_ORIENTATIONS)
            position = randbelow(BOARD_SIZE +1 -ship)
            other_position = randbelow(BOARD_SIZE)
            position_available = True
            if direction == SHIP_ORIENTATIONS[0]:
                r = other_position
                c = position
                for i in range(ship):
                    if board[r][c+i] != 0:
                        position_available = False
                if position_available:
                    for i in range(ship):
                        board[r][c+i] = 1
                    ship_added = True
            if direction == SHIP_ORIENTATIONS[1]:
                r = position
                c = other_position
                for i in range(ship):
                    if board[r+i][c] != 0:
                        position_available = False
                if position_available:
                    for i in range(ship):
                        board[r+i][c] = 1
                    ship_added = True
    return board

class Evaluator:
    """Public-key-only role. In a real protocol, run in an isolated service."""

    def __init__(self, public_key, encrypted_ship: list[int]):
        self.public_key = public_key
        self._encrypted_ship = encrypted_ship
        self._guesses: set[tuple[int, int]] = set()

    def evaluate(self, guess: tuple[int, int]) -> int:
        validate_index(guess)
        if guess in self._guesses:
            raise ValueError("You have already guessed that index.")
        pk = self.public_key

        # Paillier ciphertext multiplication adds plaintexts:
        # Enc(m) * Enc(-guess) = Enc(m - guess) mod N^2.
        responses = []
        encrypted_guess = encrypt_residue(pk, -flatten(guess))
        difference = 1
        for pos in self._encrypted_ship:
            difference = pos*encrypted_guess % pk.nsquare

            # Exponentiation multiplies the plaintext by a public-to-evaluator scalar.
            # Keep r secret from Bob. A unit maps units to units and preserves zero.
            r = random_unit(pk.n)
            blinded = pow(difference, r, pk.nsquare)

            # Re-randomize independently before returning the ciphertext.
            response = blinded * encrypt_residue(pk, 0) % pk.nsquare
            responses.append(response)
        SystemRandom().shuffle(responses)

        self._guesses.add(guess)
        return responses


def bob_is_hit(private_key, responses: list[int]) -> bool:
    """Decrypt a raw residue, then disclose only whether it equals zero."""
    prod = 1
    for r in responses:
        prod = prod * private_key.raw_decrypt(r)
    return prod == 0

total_ships = sum(SHIP_SIZES)
class Player:
    def __init__(self, name):
        self.name = name
        print(f"{self.name} generating keypair")
        pk, sk = paillier.generate_paillier_keypair(n_length=KEY_BITS)
        self.pk = pk
        self.sk = sk
        self.evaluator = None
        self.other_player_pk = None
        self.playing_board = [[0] * 10 for _ in range(10)]
        self.attempts = 0
        self.hits = 0
        self.opponent = None
        self.game_over = False

    def get_pk(self):
        return self.pk

    def get_evaluator(self):
        board = alice_create_board()
        evaluator = Evaluator(self.other_player_pk, alice_encrypt_board(self.other_player_pk, board))
        del board
        return evaluator

    def set_evaluator(self, eval):
        self.evaluator = eval

    def set_pk(self, pk):
        self.other_player_pk = pk

    def set_opponent(self, opponent):
        self.opponent = opponent

    def game_turn(self):
        if self.attempts >= BOARD_SIZE**2:
            raise RuntimeError(f"{self.name}: All positions tried without a hitting all ship; protocol error.")
        if self.game_over:
            return
        try:
            guess = get_input(self.playing_board, f"{self.name} Guess: Attempt {self.attempts+1}. Ships by {self.opponent}")
            assert guess is not None, "Game cancelled"
            response = self.evaluator.evaluate(guess)
        except ValueError as exc:
            print(f"Invalid move: {exc}")
            return
        self.attempts += 1
        if bob_is_hit(self.sk, response):
            self.playing_board[guess[0]][guess[1]] = 1
            print(f"{self.name}: HIT")
            self.hits = self.hits+1
            if self.hits == total_ships:
                print(f"{self.name}: All ships hit")
                self.game_over = True
        else:
            self.playing_board[guess[0]][guess[1]] = 2
            print(f"{self.name}: MISS")

def initiate_players(player_names: list[str]) -> list[Player]:
    players = [Player(name) for name in player_names]
    for i in range(len(players)):
        player = players[i]
        opponent = players[(i+1) % len(players)]
        player.set_opponent(opponent.name)
        player.set_pk(opponent.get_pk())
    for i in range(len(players)):
        player = players[i]
        opponent = players[(i+1) % len(players)]
        player.set_evaluator(opponent.get_evaluator())
    return players

def play_game(player_names: list[str]) -> list[str]:
    players = initiate_players(player_names)
    completions = set()
    turn = 0
    while len(completions) < len(players)-1:
        turn = turn % len(players)
        current_player = players[turn]
        if not current_player.game_over:
            current_player.game_turn()
            if current_player.game_over:
                if current_player not in completions:
                    completions.add(current_player)
        turn = turn+1
    completed_player_names = []
    for p in completions:
        completed_player_names.append(p.name)

def main() -> None:
    player_names = ["Alice", "Bob"]
    ranklist = play_game(player_names)

    print(f"Winner {ranklist[0]}")
    if len(ranklist) > 1:
        print("Ranklist:")
        for r in ranklist:
            print(r)

if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError, AssertionError):
        print("\nGame exited.")
