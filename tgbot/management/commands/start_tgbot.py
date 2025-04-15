from django.core.management.base import BaseCommand
from telebot.types import InlineKeyboardMarkup
from telegram import Bot, Update, InlineKeyboardButton
from telegram.ext import CommandHandler, CallbackContext, Updater

from balance.models import ConfigSchool

import requests
import telebot
import json
import os

from config.settings import ADMIXTURE_SIZE
from users.models import User


class Command(BaseCommand):

    def handle(self, *args, **kwargs):
        """ Запускаем Телеграм бота """

        configschool = ConfigSchool.objects.all()
        if configschool:
            configschool = configschool.first()
            BOT_TOKEN = configschool.telegram_bot_token[:-ADMIXTURE_SIZE*2]

            bot = telebot.TeleBot(BOT_TOKEN)

            @bot.message_handler(commands=['start'])
            def main(message):
                bot.send_message(message.chat.id, "Привет! Введите Ваш email: ")
                tg_id = message.from_user.id

            @bot.message_handler()
            def info(message):
                if '@' in message.text:
                    user_email = message.text.lower().strip().replace(' ', '')
                    user_filter = User.objects.filter(email=user_email)
                    if user_filter:
                        user = user_filter.first()
                        if user.tg_id:
                            bot.reply_to(message, "У этого пользователя уже заполнено поле Телеграм ID.")
                        else:
                            # user.tg_id = message.from_user.id # TODO: Не будем автоматом присваивать id в профиль, так как пользователи могут указать не свою почту и получать чужие сообщения
                            # user.save()
                            bot.reply_to(message,f'Ваш Телеграм ID {message.from_user.id}. Добавьте ID в профиль и сможете получать оповещения на телеграм.')
                    else:
                        bot.reply_to(message, 'Такой пользователь не зарегистрирован!!!')
                else:
                    bot.reply_to(message, 'Почта должна содержать символ "@"! Введите пожалуйста корректно Вашу почту:')




            bot.polling(none_stop=True)
