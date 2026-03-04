from aiogram.filters.callback_data import CallbackData


class CourseCallback(CallbackData, prefix="course"):
    course_id: str
