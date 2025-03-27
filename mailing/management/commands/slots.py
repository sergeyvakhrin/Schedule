from datetime import datetime, timedelta

from django.core.management import BaseCommand
from redis.commands.search.reducers import count

from mailing.models import DateSchedule, Lesson


class Command(BaseCommand):

    def handle(self, *args, **options):
        """
        Проверяем пропущенные слоты в расписании.
        Ищем уроки, которые должны быть в этом слоте. TODO: НЕ СДАЛАН ПОИСК
        Создаем потерянный слот.
        """
        print("В текущей реализации сервиса эта команда не требуется.")
        # new_schedule = []
        #
        # schedule_exists = DateSchedule.objects.all().exists()
        # if schedule_exists:
        #     schedule = DateSchedule.objects.all()
        #
        # lessons_exists = Lesson.objects.all().exists()
        # if lessons_exists:
        #     lessons = Lesson.objects.all()
        #
        # if schedule_exists or lessons_exists:
        #     print("В базе есть слоты расписания или уроки.")
        #
        #     first_schedule = schedule.order_by('date_schedule', 'time_schedule')
        #     first_date_schedule = first_schedule[0].date_schedule
        #     first_time_schedule = first_schedule[0].time_schedule
        #     date_str = f'{first_date_schedule} {first_time_schedule}'
        #     first_datetime_schedule = datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
        #
        #     last_schedule = schedule.order_by('-date_schedule', '-time_schedule')
        #     last_date_schedule = last_schedule[0].date_schedule
        #     last_time_schedule = last_schedule[0].time_schedule
        #     date_str = f'{last_date_schedule} {last_time_schedule}'
        #     last_datetime_schedule = datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
        #
        #     print('Расписание включает даты:', first_datetime_schedule, '/', last_datetime_schedule)
        #     print('Проверка и создание пропущенных слотов...')
        #
        #     first_year = first_datetime_schedule.year
        #     start_datetime = f'{first_year}-01-01 08:00'
        #     start_datetime = datetime.strptime(start_datetime, '%Y-%m-%d %H:%M')
        #     last_year = last_datetime_schedule.year
        #     finish_datetime = f'{last_year}-12-31 20:00'
        #     finish_datetime = datetime.strptime(finish_datetime, '%Y-%m-%d %H:%M')
        #
        #     count_create_slots = 0
        #     while start_datetime <= finish_datetime:
        #         slot_date = start_datetime.date()
        #         slot_time = start_datetime.time()
        #         slot_schedule = schedule.filter(date_schedule=slot_date).filter(time_schedule=slot_time).exists()
        #
        #         if not slot_schedule:
        #             # Если слот не существует, хотим создать его и прикрепить к нему уроки
        #             if lessons_exists and lessons.filter(date_lesson=slot_date, time_lesson=slot_time):
        #                 print("В базе со слотами есть уроки 1")
        #                 print("Добавляем уроки в создаваемые слоты 1")
        #                 # Получаю список уроков на конкретный день и время
        #                 lesson_list = lessons.filter(date_lesson=slot_date, time_lesson=slot_time)
        #                 # Создаю новый слот в расписании
        #                 new_slot_schedule = DateSchedule.objects.create(date_schedule=slot_date, time_schedule=slot_time)
        #                 # Добавляю в новый слот полученные уроки
        #                 new_slot_schedule.lesson_list.set(lesson_list)
        #             else:
        #                 new_schedule.append(DateSchedule(date_schedule=slot_date, time_schedule=slot_time))
        #             count_create_slots += 1
        #         else:
        #             # Хотим проверить, все ли уроки привязаны к слоту
        #             if lessons_exists and lessons.filter(date_lesson=slot_date, time_lesson=slot_time):
        #                 print("В базе со слотами есть уроки 2")
        #                 print("Добавляем уроки в создаваемые слоты 2")
        #                 DateSchedule.objects.filter(date_schedule=slot_date, time_schedule=slot_time).delete()
        #                 # Получаю список уроков на конкретный день и время
        #                 lesson_list = lessons.filter(date_lesson=slot_date, time_lesson=slot_time)
        #                 # Получаем текущий слот в расписании
        #                 new_slot_schedule = DateSchedule.objects.create(date_schedule=slot_date, time_schedule=slot_time)
        #                 # Добавляю в новый слот полученные уроки
        #                 new_slot_schedule.lesson_list.set(lesson_list)
        #                 count_create_slots += 1
        #
        #         start_datetime = start_datetime + timedelta(hours=1)
        #
        #         if_date = start_datetime.date()
        #         if_time = start_datetime.time()
        #         if str(if_time) == '21:00:00':
        #             start_datetime = f'{if_date} 08:00'
        #             start_datetime = datetime.strptime(start_datetime, '%Y-%m-%d %H:%M')
        #             start_datetime = start_datetime + timedelta(days=1)
        #
        #     print("Создано слотов:", count_create_slots)
        #     DateSchedule.objects.bulk_create(new_schedule)
        # else:
        #     print("В базе НЕТ слотов расписания и уроков.")
