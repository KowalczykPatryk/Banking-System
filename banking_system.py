from dataclasses import dataclass, field
from typing import Generator, Optional
from abc import ABC, abstractmethod
import logging
from enum import Enum
import sqlite3
from threading import Thread
from queue import Queue


class EmptyNameError(Exception):
    def __init__(self, message):
        self.message = message
        super().__init__(self.message)

    def __str__(self):
        return f"Error message: {self.message}"
    

class StyleModes(Enum):
    UPPER = 0
    LOWER = 1
    CAPITALIZE = 2


def style_input_strings(mode: StyleModes = StyleModes.CAPITALIZE):
    def decorator(func):
        def wrapper(*args: tuple, **kwargs: dict):
            args = list(args)
            for i in range(len(args)):
                if isinstance(args[i], str): 
                    args[i] = args[i].strip()
                    if mode == StyleModes.UPPER:
                        args[i] = args[i].upper()
                    elif mode == StyleModes.LOWER:
                        args[i] = args[i].lower()
                    elif mode == StyleModes.CAPITALIZE:
                        args[i] = args[i].capitalize()
            return func(*args, **kwargs)
        return wrapper
    return decorator


class Utils:
    _generators: dict = {}

    @classmethod
    def init_generator(cls, name: str, start_value: int = 1) -> None:
        if name not in cls._generators:
            cls._generators[name] = cls._counter(start_value)

    @classmethod
    def generate_id(cls, name: str) -> int:
        return next(cls._generators[name])

    @staticmethod
    def _counter(start_value: int = 1) -> Generator[int, None, None]:
        count = start_value
        while True:
            yield count
            count += 1


class Database:
    def __init__(self):
        self.filename: str = None
        self.queue = Queue()
        self.thread = Thread(target=self.worker)
        self.thread.start()

    def worker(self):
        while True:
            func, args = self.queue.get()
            if func is None:
                self.queue.task_done()
                break
            func(*args)
            self.queue.task_done()

    def run(self, func, *args):
        self.queue.put((func, args))

    def shutdown(self):
        self.queue.put((None, ()))
        self.queue.join()
        self.thread.join()

    def sync(self):
        self.queue.join()

    def init_database(self, name: str) -> None:
        self.filename = name+".sqlite"
        with sqlite3.connect(self.filename, check_same_thread=False) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS bank (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS client (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    first_name TEXT NOT NULL,
                    last_name TEXT NOT NULL,
                    cash_amount DECIMAL(14,2) DEFAULT 0
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS bank_client (
                    bank_id INTEGER,
                    client_id INTEGER,
                    PRIMARY KEY (bank_id, client_id)
                )
            """)

    def load(self, banks: dict) -> None:
        with sqlite3.connect(self.filename, check_same_thread=False) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM bank
            """)
            for bank_id, name in cursor.fetchall():
                banks[int(bank_id)] = Bank(name, int(bank_id))

            cursor.execute("""
                SELECT * FROM client
            """)
            client_rows = cursor.fetchall()
            cursor.execute("""
                SELECT * FROM bank_client
            """)
            bank_client_rows = cursor.fetchall()

            for bank_id, client_id in bank_client_rows:
                for client_id, first_name, last_name, cash_amount in client_rows:
                    banks[int(bank_id)].add_client(Client(first_name, last_name, float(cash_amount), int(client_id)))
            
            cursor.execute("""
                SELECT COALESCE(MAX(b.id), 0) FROM bank b
            """)
            max_bank_id = int(cursor.fetchone()[0])
            Utils.init_generator("bank", start_value=max_bank_id+1)
            cursor.execute("""
                SELECT COALESCE(MAX(c.id), 0) FROM client c
            """)
            max_client_id = int(cursor.fetchone()[0])
            Utils.init_generator("client", start_value=max_client_id+1)

    def save(self, banks: dict) -> None:
        with sqlite3.connect(self.filename, check_same_thread=False) as conn:
            cursor = conn.cursor()
            for bank_id, bank in banks.items():
                cursor.execute("SELECT * FROM bank WHERE id = ?", (bank_id,))
                if not cursor.fetchone():
                    cursor.execute("INSERT INTO bank (id, name) VALUES (?, ?)", (bank_id, bank.name))
                for client_id, client in bank.clients.items():
                    cursor.execute("SELECT * FROM client WHERE id = ?", (client_id,))
                    client_row = cursor.fetchone()
                    if not client_row:
                        cursor.execute("INSERT INTO client (id, first_name, last_name, cash_amount) VALUES (?, ?, ?, ?)", (client_id, client.first_name, client.last_name, client.cash_amount))
                    else:
                        cursor.execute("UPDATE client SET cash_amount = ? WHERE id = ?", (client.cash_amount, client_id))
                    cursor.execute("SELECT * FROM bank_client WHERE bank_id = ? AND client_id = ?", (bank_id, client_id))
                    if not cursor.fetchone():
                        cursor.execute("INSERT INTO bank_client (bank_id, client_id) VALUES (?, ?)", (bank_id, client_id))


class Person(ABC):
    @abstractmethod
    def has_special_access(self) -> bool:
        pass


@dataclass
class Client(Person):
    _first_name: str
    _last_name: str
    _cash_amount: Optional[float] = field(default=None)
    _client_id: Optional[int] = field(default=None)

    def __post_init__(self):
        self.first_name = self._first_name
        self.last_name = self._last_name
        if self._client_id is None:
            self._client_id = Utils.generate_id("client")
        if self._cash_amount is None:
            self._cash_amount = 0

    @property
    def client_id(self) -> int:
        return self._client_id
    
    @property
    def first_name(self) -> str:
        return self._first_name
    
    @first_name.setter
    @style_input_strings()
    def first_name(self, name: str):
        if not name:
            raise EmptyNameError("First name cannot be empty.")
        self._first_name = name
    
    @property
    def last_name(self) -> str:
        return self._last_name
    
    @last_name.setter
    @style_input_strings()
    def last_name(self, name: str):
        if not name:
            raise EmptyNameError("Last name cannot be empty.")
        self._last_name = name
    
    @property
    def cash_amount(self) -> float:
        return self._cash_amount
    
    @cash_amount.setter
    def cash_amount(self, amount: float):
        self._cash_amount = amount

    def has_special_access(self) -> bool:
        return False
    

class Bank:
    def __init__(self, name: str, bank_id: int = None):
        if bank_id is None:
            bank_id = Utils.generate_id("bank")
        self.bank_id: int = bank_id
        self.name: str = name
        self.clients: dict = {}
        self.bank_log: logging.Logger = logging.getLogger(__name__)
        logging.basicConfig(filename=f"{self.name}_bank_log.log", level=logging.INFO)

    def add_client(self, client: Client) -> None:
        self.clients[client.client_id] = client
        self.bank_log.info("New client credentials: client_id = %d, first_name = %s, last_name = %s, cash_amount = %f", client.client_id, client.first_name, client.last_name, client.cash_amount)

    def input_cash(self, client_id: int, cash_amount: float) -> None:
        self.clients[client_id].cash_amount += cash_amount
        self.bank_log.info("Cash deposit: client_id = %d, cash_amount = %f", client_id, cash_amount)

    def withdraw_cash(self, client_id: int, cash_amount: float) -> None:
        self.clients[client_id].cash_amount -= cash_amount
        self.bank_log.info("Cash withdrawal: client_id = %d, cash_amount = %f", client_id, cash_amount)

    def account_status(self, client_id: int) -> float:
        return self.clients[client_id].cash_amount
            
    def transfer_money(self, payer_id: int, receiver_id: int, cash_amount: float) -> None:
        self.clients[payer_id].cash_amount -= cash_amount
        self.clients[receiver_id].cash_amount += cash_amount
        self.bank_log.info("Cash transfer: payer_id = %d, receiver_id = %d, cash_amount = %f", payer_id, receiver_id, cash_amount)


class BankingSystem:
    def __init__(self):
        self.banks: dict = {}
        self.database: Database = Database()

    def load_info_from_database(self, name: str) -> None:
        self.database.run(self.database.init_database, name)
        self.database.run(self.database.load, self.banks)
        self.database.sync()

    def save_info_to_database(self) -> None:
        self.database.run(self.database.save, self.banks)

    def add_bank(self, bank: Bank) -> bool:
        if bank.bank_id not in self.banks:
            self.banks[bank.bank_id] = bank
            return True
        return False
    def exit(self):
        self.save_info_to_database()
        self.database.shutdown()

if __name__ == "__main__":
    print("Starting banking system...")

    banking_system = BankingSystem()

    banking_system.load_info_from_database("banking_system")

    print("\n=== DEMO: Creating Bank ===")
    mBank = Bank("MicroBank")
    banking_system.add_bank(mBank)
    print(f"Created bank: {mBank.name} (bank_id={mBank.bank_id})")

    print("\n=== DEMO: Adding Clients ===")
    c1 = Client("john", "doe")
    c2 = Client("alice", "smith")
    mBank.add_client(c1)
    mBank.add_client(c2)

    print(f"Added Client 1: {c1.client_id}, {c1.first_name} {c1.last_name}")
    print(f"Added Client 2: {c2.client_id}, {c2.first_name} {c2.last_name}")

    print("\n=== DEMO: Depositing Money ===")
    mBank.input_cash(c1.client_id, 250.0)
    mBank.input_cash(c2.client_id, 500.0)
    print(f"{c1.first_name} now has: {mBank.account_status(c1.client_id)}")
    print(f"{c2.first_name} now has: {mBank.account_status(c2.client_id)}")

    print("\n=== DEMO: Withdrawing Money===")
    mBank.withdraw_cash(c1.client_id, 100.0)
    print(f"{c1.first_name} now has: {mBank.account_status(c1.client_id)}")

    print("\n=== DEMO: Transfer Money ===")
    mBank.transfer_money(c2.client_id, c1.client_id, 200.0)
    print(f"After transfer, {c1.first_name}: {mBank.account_status(c1.client_id)}")
    print(f"After transfer, {c2.first_name}: {mBank.account_status(c2.client_id)}")

    banking_system.exit()
