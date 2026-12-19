import unittest
from math import gcd
import copy

from phe import paillier
from game_low_mem import BOARD_SIZE, SHIP_SIZES, SHIP_ORIENTATIONS, Evaluator, alice_encrypt_board, alice_create_board, bob_is_hit, random_unit


class DemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Tiny keys for tests ONLY. The normal demo generates 3072-bit keys.
        cls.pk, cls.sk = paillier.generate_paillier_keypair(n_length=512)

    def make_all_boards(self):
        boards = []
        for ship1_r in range(BOARD_SIZE):
            for ship1_c in range(BOARD_SIZE):
                for ship1_d in SHIP_ORIENTATIONS:
                    for ship2_r in range(BOARD_SIZE):
                        for ship2_c in range(BOARD_SIZE):
                            for ship2_d in SHIP_ORIENTATIONS:
                                for ship3_r in range(BOARD_SIZE):
                                    for ship3_c in range(BOARD_SIZE):
                                        for ship3_d in SHIP_ORIENTATIONS:
                                            for ship4_r in range(BOARD_SIZE):
                                                for ship4_c in range(BOARD_SIZE):
                                                    for ship4_d in SHIP_ORIENTATIONS:
                                                        for ship5_r in range(BOARD_SIZE):
                                                            for ship5_c in range(BOARD_SIZE):
                                                                for ship5_d in SHIP_ORIENTATIONS:
                                                                    board = [[0] * 10 for _ in range(10)]
                                                                    overlapped = False
                                                                    try:
                                                                        if ship1_d == SHIP_ORIENTATIONS[0]:
                                                                            for i in range(SHIP_SIZES[0]):
                                                                                if board[ship1_r][ship1_c+i] == 0:
                                                                                    board[ship1_r][ship1_c+i] = 1
                                                                                else:
                                                                                    overlapped = True
                                                                        if ship1_d == SHIP_ORIENTATIONS[1]:
                                                                            for i in range(SHIP_SIZES[0]):
                                                                                if board[ship1_r+i][ship1_c] == 0:
                                                                                    board[ship1_r+i][ship1_c] = 1
                                                                                else:
                                                                                    overlapped = True

                                                                        if ship2_d == SHIP_ORIENTATIONS[0]:
                                                                            for i in range(SHIP_SIZES[1]):
                                                                                if board[ship2_r][ship2_c+i] == 0:
                                                                                    board[ship2_r][ship2_c+i] = 1
                                                                                else:
                                                                                    overlapped = True
                                                                        if ship2_d == SHIP_ORIENTATIONS[1]:
                                                                            for i in range(SHIP_SIZES[1]):
                                                                                if board[ship2_r+i][ship2_c] == 0:
                                                                                    board[ship2_r+i][ship2_c] = 1
                                                                                else:
                                                                                    overlapped = True


                                                                        if ship3_d == SHIP_ORIENTATIONS[0]:
                                                                            for i in range(SHIP_SIZES[2]):
                                                                                if board[ship3_r][ship3_c+i] == 0:
                                                                                    board[ship3_r][ship3_c+i] = 1
                                                                                else:
                                                                                    overlapped = True
                                                                        if ship3_d == SHIP_ORIENTATIONS[1]:
                                                                            for i in range(SHIP_SIZES[2]):
                                                                                if board[ship3_r+i][ship3_c] == 0:
                                                                                    board[ship3_r+i][ship3_c] = 1
                                                                                else:
                                                                                    overlapped = True

                                                                        if ship4_d == SHIP_ORIENTATIONS[0]:
                                                                            for i in range(SHIP_SIZES[3]):
                                                                                if board[ship4_r][ship4_c+i] == 0:
                                                                                    board[ship4_r][ship4_c+i] = 1
                                                                                else:
                                                                                    overlapped = True
                                                                        if ship4_d == SHIP_ORIENTATIONS[1]:
                                                                            for i in range(SHIP_SIZES[3]):
                                                                                if board[ship4_r+i][ship4_c] == 0:
                                                                                    board[ship4_r+i][ship4_c] = 1
                                                                                else:
                                                                                    overlapped = True

                                                                        if ship5_d == SHIP_ORIENTATIONS[0]:
                                                                            for i in range(SHIP_SIZES[4]):
                                                                                if board[ship5_r][ship5_c+i] == 0:
                                                                                    board[ship5_r][ship5_c+i] = 1
                                                                                else:
                                                                                    overlapped = True
                                                                        if ship5_d == SHIP_ORIENTATIONS[1]:
                                                                            for i in range(SHIP_SIZES[4]):
                                                                                if board[ship5_r+i][ship5_c] == 0:
                                                                                    board[ship5_r+i][ship5_c] = 1
                                                                                else:
                                                                                    overlapped = True
                                                                    except IndexError:
                                                                        overlapped = True # Also for overflow

                                                                    if not overlapped:
                                                                        boards.append(board)
        return boards                                            

    def make_some_boards(self):
        COUNT = 5
        boards = []
        for _ in range(COUNT):
            boards.append(alice_create_board())
        return boards

    def test_every_ship_and_guess(self):
        # for board in self.make_all_boards(): #Please dont run this unless you have a really big computer
        for board in self.make_some_boards():
            evaluator = Evaluator(self.pk, alice_encrypt_board(self.pk, copy.deepcopy(board)))
            for guess_r in range(BOARD_SIZE):
                for guess_c in range(BOARD_SIZE):
                    guess = (guess_r, guess_c)
                    with self.subTest(board=board, guess=guess):
                        responses = evaluator.evaluate(guess)
                        self.assertEqual(bob_is_hit(self.sk, responses), board[guess[0]][guess[1]] == 1)
                        for r in responses:
                            value = self.sk.raw_decrypt(r)
                            if board[guess[0]][guess[1]] != 1:
                                self.assertEqual(gcd(value, self.pk.n), 1)

    def test_invalid_and_repeated_guesses(self):
        evaluator = Evaluator(self.pk, alice_encrypt_board(self.pk, alice_create_board()))
        for bad_r in (-1, BOARD_SIZE, "1", True):
            for bad_c in (-1, BOARD_SIZE, "1", True):
                with self.assertRaises(ValueError):
                    evaluator.evaluate((bad_r, bad_c))
        evaluator.evaluate((1,1))
        with self.assertRaises(ValueError):
            evaluator.evaluate((1,1))

    def test_unit_sampler(self):
        for _ in range(100):
            r = random_unit(35)
            self.assertTrue(0 < r < 35 and gcd(r, 35) == 1)


if __name__ == "__main__":
    unittest.main()
