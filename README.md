# Banking System

A comprehensive Python banking system implementation demonstrating object-oriented design patterns, database persistence, and concurrent processing.

## Features

- **Multi-Bank Management**: Support for multiple independent banking institutions
- **Client Account Operations**: Deposits, withdrawals, and inter-client transfers
- **SQLite Persistence**: Automatic database initialization, loading, and saving
- **Asynchronous Database Operations**: Thread-safe queue-based processing
- **Input Validation**: Decorator-based string formatting and validation
- **Comprehensive Logging**: Per-bank transaction logging
- **ID Generation**: Automated unique identifier management for banks and clients

## Architecture

### Core Components

- **BankingSystem**: Central coordinator managing multiple banks and database operations
- **Bank**: Individual banking institution managing client accounts and transactions
- **Client**: Dataclass-based client representation with property validation
- **Database**: Thread-safe database handler with queue-based operations
- **Utils**: ID generation using generator pattern

### Design Patterns

- Abstract Base Classes for extensibility
- Decorator pattern for input validation
- Generator pattern for ID management

## Database Schema

The system uses SQLite with three tables:

- `bank`: Banking institution records
- `client`: Client account information
- `bank_client`: Many-to-many relationship mapping

## Requirements

- Python 3.8+
- SQLite3 (included in Python standard library)

## Transaction Operations

- **Deposit**: `bank.input_cash(client_id, amount)`
- **Withdrawal**: `bank.withdraw_cash(client_id, amount)`
- **Transfer**: `bank.transfer_money(payer_id, receiver_id, amount)`
- **Balance Check**: `bank.account_status(client_id)`

## Logging

Each bank maintains a separate log file (`{bank_name}_bank_log.log`) recording:

- Client registration
- Cash deposits and withdrawals
- Money transfers between clients

## Thread Safety

Database operations are processed through a dedicated worker thread, ensuring thread-safe access to SQLite connections and preventing race conditions.

## License

This project is available for educational and demonstration purposes.
