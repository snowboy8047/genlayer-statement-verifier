# v0.4.0# v0.4.0
# { "Depends": "py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0" }
import genlayer as gl


class StatementVerifier(gl.contract.Contract):
    statement: str
    is_verified: bool

    def __init__(self, statement: str):
        self.statement = statement
        self.is_verified = False

    @gl.public.write
    def verify_statement(self, expected: str) -> None:
        self.is_verified = self.statement.strip().lower() == expected.strip().lower()

    @gl.public.view
    def get_statement(self) -> str:
        return self.statement

    @gl.public.view
    def get_verified(self) -> bool:
        return self.is_verified
