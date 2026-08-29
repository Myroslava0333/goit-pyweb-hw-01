from abc import ABC, abstractmethod
from collections import UserDict
from datetime import datetime, date, timedelta


# =========================
# Data / business logic
# =========================

class Field:

    def __init__(self, value):
        self.value = value

    def __str__(self):
        return str(self.value)


class Name(Field):
    pass


class Phone(Field):

    def __init__(self, value):
        if not (value.isdigit() and len(value) == 10):
            raise ValueError("Phone number must contain exactly 10 digits.")

        super().__init__(value)


class Birthday(Field):

    def __init__(self, value):
        try:
            datetime.strptime(value, "%d.%m.%Y")
            super().__init__(value)
        except ValueError:
            raise ValueError("Invalid date format. Use DD.MM.YYYY")


class Record:

    def __init__(self, name):
        self.name = Name(name)
        self.phones = []
        self.birthday = None

    def add_phone(self, phone):
        self.phones.append(Phone(phone))

    def remove_phone(self, phone):
        found_phone = self.find_phone(phone)

        if found_phone:
            self.phones.remove(found_phone)

    def edit_phone(self, old_phone, new_phone):
        phone_obj = self.find_phone(old_phone)

        if not phone_obj:
            raise ValueError(f"Phone {old_phone} not found.")

        index = self.phones.index(phone_obj)
        self.phones[index] = Phone(new_phone)

    def find_phone(self, phone):
        for p in self.phones:
            if p.value == phone:
                return p

        return None

    def add_birthday(self, birthday_str):
        self.birthday = Birthday(birthday_str)

    def __str__(self):
        phones = "; ".join(p.value for p in self.phones) if self.phones else "none"
        birthday = f", birthday: {self.birthday}" if self.birthday else ""

        return f"Contact name: {self.name.value}, phones: {phones}{birthday}"


class AddressBook(UserDict):

    def add_record(self, record):
        self.data[record.name.value] = record

    def find(self, name):
        return self.data.get(name)

    def delete(self, name):
        if name in self.data:
            del self.data[name]

    def get_upcoming_birthdays(self):
        today = date.today()
        upcoming_birthdays = []

        for record in self.data.values():

            if record.birthday is None:
                continue

            birthday_date = datetime.strptime(
                record.birthday.value,
                "%d.%m.%Y"
            ).date()

            birthday_this_year = birthday_date.replace(year=today.year)

            if birthday_this_year < today:
                birthday_this_year = birthday_this_year.replace(
                    year=today.year + 1
                )

            days_until_birthday = (birthday_this_year - today).days

            if 0 <= days_until_birthday <= 7:
                congratulation_date = birthday_this_year

                # Saturday = 5, Sunday = 6
                if congratulation_date.weekday() == 5:
                    congratulation_date += timedelta(days=2)

                elif congratulation_date.weekday() == 6:
                    congratulation_date += timedelta(days=1)

                upcoming_birthdays.append({
                    "name": record.name.value,
                    "birthday": congratulation_date.strftime("%d.%m.%Y")
                })

        return upcoming_birthdays

    def __str__(self):

        if not self.data:
            return "Address book is empty."

        return "\n".join(
            str(record) for record in self.data.values()
        )


# =========================
# Error handling and commands
# =========================

def input_error(func):

    def inner(*args, **kwargs):

        try:
            return func(*args, **kwargs)

        except ValueError as e:
            return str(e)

        except KeyError:
            return "Contact not found."

        except IndexError:
            return "Enter the required argument for the command."

        except AttributeError:
            return "Contact not found."

    return inner


def parse_input(user_input):

    parts = user_input.strip().split()

    if not parts:
        return "", []

    command = parts[0].lower()
    args = parts[1:]

    return command, args


@input_error
def add_contact(args, book: AddressBook):

    name, phone, *_ = args

    record = book.find(name)

    message = "Contact updated."

    if record is None:
        record = Record(name)
        book.add_record(record)
        message = "Contact added."

    if phone:
        record.add_phone(phone)

    return message


@input_error
def change_contact(args, book: AddressBook):

    name, old_phone, new_phone, *_ = args

    record = book.find(name)
    record.edit_phone(old_phone, new_phone)

    return "Contact updated."


@input_error
def show_phone(args, book: AddressBook):

    name = args[0]
    record = book.find(name)

    if not record.phones:
        return f"No phone numbers found for {name}."

    return "; ".join(p.value for p in record.phones)


@input_error
def show_all(book: AddressBook):
    return list(book.data.values())


@input_error
def add_birthday(args, book: AddressBook):

    name, birthday, *_ = args
    record = book.find(name)

    record.add_birthday(birthday)

    return "Birthday added."


@input_error
def show_birthday(args, book: AddressBook):

    name = args[0]
    record = book.find(name)

    if not record.birthday:
        return f"Birthday for {name} is not set."

    return str(record.birthday)


@input_error
def birthdays(args, book: AddressBook):

    upcoming = book.get_upcoming_birthdays()

    if not upcoming:
        return "No upcoming birthdays in the next 7 days."

    return "\n".join(
        f"{item['name']}: {item['birthday']}"
        for item in upcoming
    )


# =========================
# User interface abstraction
# =========================

class UserView(ABC):

    @abstractmethod
    def show_welcome(self):
        pass

    @abstractmethod
    def show_goodbye(self):
        pass

    @abstractmethod
    def show_commands(self):
        pass

    @abstractmethod
    def get_command(self):
        pass

    @abstractmethod
    def show_message(self, message):
        pass

    @abstractmethod
    def show_contact(self, record):
        pass

    @abstractmethod
    def show_contacts(self, records):
        pass


class ConsoleView(UserView):

    def show_welcome(self):
        print("Welcome to the assistant bot!")

    def show_goodbye(self):
        print("Good bye!")

    def show_commands(self):
        print("""
Available commands:
  hello
  add <name> <phone>
  change <name> <old_phone> <new_phone>
  phone <name>
  all
  add-birthday <name> <DD.MM.YYYY>
  show-birthday <name>
  birthdays
  close / exit
""")

    def get_command(self):
        return input("Enter a command: ")

    def show_message(self, message):
        print(message)

    def show_contact(self, record):
        print(record)

    def show_contacts(self, records):
        records = list(records)

        if not records:
            print("Address book is empty.")
            return

        for record in records:
            self.show_contact(record)


# =========================
# Application
# =========================

def main(view: UserView):

    book = AddressBook()

    view.show_welcome()
    view.show_commands()

    while True:

        user_input = view.get_command()
        command, args = parse_input(user_input)

        if not command:
            continue

        if command in ["close", "exit"]:
            view.show_goodbye()
            break

        elif command == "hello":
            view.show_message("How can I help you?")

        elif command == "add":
            view.show_message(add_contact(args, book))

        elif command == "change":
            view.show_message(change_contact(args, book))

        elif command == "phone":
            view.show_message(show_phone(args, book))

        elif command == "all":
            records = show_all(book)

            if isinstance(records, str):
                view.show_message(records)
            else:
                view.show_contacts(records)

        elif command == "add-birthday":
            view.show_message(add_birthday(args, book))

        elif command == "show-birthday":
            view.show_message(show_birthday(args, book))

        elif command == "birthdays":
            view.show_message(birthdays(args, book))

        elif command == "help":
            view.show_commands()

        else:
            view.show_message("Invalid command.")


if __name__ == "__main__":
    main(ConsoleView())