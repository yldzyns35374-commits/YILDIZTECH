"""Geriye dönük uyumluluk: eski V1 komutu artık BÖRÜ terminal arayüzünü açar."""

from server.ai.boru.cli import run

__all__ = ["run"]

if __name__ == "__main__":
    run()
