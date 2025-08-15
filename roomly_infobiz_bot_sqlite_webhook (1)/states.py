from aiogram.dispatcher.filters.state import State, StatesGroup

class LeadForm(StatesGroup):
    name = State()
    phone = State()
    email = State()
