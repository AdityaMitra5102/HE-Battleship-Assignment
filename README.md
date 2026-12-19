# Homomorphic Encryption: Battleship board (Aditya Mitra)


## Run

Use Python 3.10+ and [uv](https://docs.astral.sh/uv/):

```sh
uv sync
uv run game.py
uv run game_low_mem.py
uv run python -m unittest discover -s tests
```

Or install `phe==1.5.0` and `textual==8.2.8` in a virtual environment and run `python game.py` or `python game_low_mem.py`.
Key generation and encrypted operations may take a few seconds.

## Protocol and threat model - `game.py`

1. Bob creates a Paillier keypair and sends only the public key to Alice and the evaluator.
2. Alice chooses generates her secret board(m) by placing the 5 ships on a 10x10 matrix sends Enc(m) to the evaluator, never to Bob.
3. For each valid public guess g for position r, c, the evaluator subtracts 1 homomorphically from the rxcth position of the ciphertext matrix, raises the difference to a fresh uniformly sampled unit r modulo N, and independently re-randomizes with Enc(0).
4. Bob decrypts the response using raw modular decoding. Zero means hit; a nonzero unit means miss. The program prints only that outcome.

This encrypts all 100 positions of the matrix, resulting in 100*3072 = 307200 bits or around 38kB ciphertext. Which is pretty big. The next section is for the same game but with a considerably lower memory fingerprint.

## Protocol and threat model - `game_low_mem.py`

1. Bob creates a Paillier keypair and sends only the public key to Alice and the evaluator.
2. Alice chooses generates her secret board by placing the 5 ships on a 10x10 matrix. Only the posisitions of the matrix where the ships are there are flattened and added to a an array of size 16 (m). Alice encrypts this array and sends Enc(m) to the evaluator, never to Bob.
3. For each valid public guess g for position r, c, the evaluator flattens r, c to get the position as integer. Evaluator then subtracts that homomorphically from all elements of the ciphertext matrix, raises the difference to a fresh uniformly sampled unit r modulo N, and independently re-randomizes with Enc(0). These differences are shuffled in order and sent to bob.
4. Bob decrypts the each response using raw modular decoding and multiplies them. The product being Zero means hit; a nonzero unit means miss. The program prints only that outcome.

This encrypts only 16 positions of the matrix, resulting in 16*3072 = 49152 bits or around 6kB ciphertext only. 

This is an **honest-but-curious, non-colluding role simulation**. The evaluator sees guesses; Alice knows her own board. Bob receives only blinded responses. Bob must never receive the encrypted secret directly, since he holds its key. All roles run in one Python process for demonstration, so inspecting process memory or modifying the program bypasses the separation. There is no malicious-party security, authenticated transport, or proof of valid ship placement. Unrestricted guesses eventually reveal the position as intended by the game.

## Screenshots:

![](./images/ss1.png)

![](./images/ss2.png)

![](./images/sserr.png)

## References
Reference: [python-paillier documentation](https://python-paillier.readthedocs.io/en/latest/usage.html).

Reference: [python textual documentation](https://textual.textualize.io/)