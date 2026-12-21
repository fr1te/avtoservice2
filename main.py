from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from kivy.app import App
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput

import db
from entities import ALL_ENTITIES

ACCENT = (0.94, 0.51, 0.0, 1)
DARK = (0.13, 0.145, 0.17, 1)
LIGHT = (0.95, 0.96, 0.97, 1)

STATUS_COLORS = {
    "Выдан": (0.12, 0.51, 0.24, 1),
    "Готов к выдаче": (0.0, 0.59, 0.53, 1),
    "В работе": (0.86, 0.47, 0.0, 1),
    "Ожидает запчасти": (0.75, 0.2, 0.2, 1),
    "Отменён": (0.5, 0.5, 0.5, 1),
}

PAD = dp(12)
GAP = dp(8)
BTN_H = dp(44)
INPUT_H = dp(42)
LABEL_H = dp(20)


def fmt(value):
    if value is None:
        return ""
    if isinstance(value, (datetime, date)):
        return value.strftime("%d.%m.%Y")
    if isinstance(value, Decimal):
        return "{:,.2f}".format(value).replace(",", " ")
    return str(value)


def show_msg(title, text):
    popup = Popup(
        title=title,
        content=Label(text=text, halign="center", valign="middle", font_size=sp(14)),
        size_hint=(0.9, 0.35),
    )
    popup.open()
    return popup


# ---------- Экран входа ----------
class LoginScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        root = BoxLayout(orientation="vertical")

        scroll = ScrollView(size_hint=(1, 1))
        layout = BoxLayout(orientation="vertical", padding=PAD, spacing=GAP,
                           size_hint_y=None)
        layout.bind(minimum_height=layout.setter("height"))

        layout.add_widget(Label(
            text="АВТОСЕРВИС", font_size=sp(22), bold=True,
            color=ACCENT, size_hint_y=None, height=dp(48)))
        layout.add_widget(Label(
            text="Учёт заказ-нарядов", color=(0.7, 0.7, 0.7, 1),
            font_size=sp(12), size_hint_y=None, height=dp(24)))

        layout.add_widget(Label(text="Логин", font_size=sp(13),
                                size_hint_y=None, height=LABEL_H))
        self.login = TextInput(multiline=False, size_hint_y=None,
                               height=INPUT_H, font_size=sp(14))
        layout.add_widget(self.login)

        layout.add_widget(Label(text="Пароль", font_size=sp(13),
                                size_hint_y=None, height=LABEL_H))
        self.password = TextInput(multiline=False, password=True,
                                  size_hint_y=None, height=INPUT_H, font_size=sp(14))
        layout.add_widget(self.password)

        btn = Button(text="Войти", background_color=ACCENT,
                     size_hint_y=None, height=BTN_H, font_size=sp(15))
        btn.bind(on_release=self.do_login)
        layout.add_widget(btn)

        scroll.add_widget(layout)
        root.add_widget(scroll)
        self.add_widget(root)

    def do_login(self, *_):
        login = self.login.text.strip()
        password = self.password.text
        if not login or not password:
            show_msg("Вход", "Введите логин и пароль.")
            return
        try:
            count = db.scalar(
                "SELECT COUNT(*) FROM users WHERE login = %s AND password_hash = %s",
                (login, db.hash_password(password)))
        except Exception as exc:
            show_msg("Ошибка", "Не удалось подключиться к БД.\n{}".format(exc))
            return
        if count != 1:
            show_msg("Вход", "Неверный логин или пароль.")
            return
        self.password.text = ""
        self.manager.current = "main"
        self.manager.get_screen("main").set_user(login)


# ---------- Главный экран ----------
class MainScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.entity = None
        self.rows = []
        self.columns = []

        root = BoxLayout(orientation="vertical")

        top = BoxLayout(size_hint_y=None, height=dp(44), padding=(PAD, 0), spacing=dp(4))
        self.title_lbl = Label(text="Заказ-наряды", bold=True, font_size=sp(15),
                               halign="left", valign="middle", size_hint_x=0.6)
        top.add_widget(self.title_lbl)
        self.user_lbl = Label(text="", size_hint_x=0.25,
                              color=(0.7, 0.7, 0.7, 1), font_size=sp(11))
        top.add_widget(self.user_lbl)
        out = Button(text="Выйти", size_hint_x=0.15,
                     background_color=(0.6, 0.2, 0.2, 1), font_size=sp(11))
        out.bind(on_release=self.logout)
        top.add_widget(out)
        root.add_widget(top)

        tabs = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(2),
                         padding=(dp(2), dp(2)))
        for e in ALL_ENTITIES:
            b = Button(text=e.title, font_size=sp(11))
            b.bind(on_release=lambda inst, ent=e: self.open_entity(ent))
            tabs.add_widget(b)
        root.add_widget(tabs)

        search_bar = BoxLayout(size_hint_y=None, height=dp(42),
                               padding=(dp(6), dp(4)), spacing=dp(4))
        self.search = TextInput(hint_text="Поиск...", multiline=False,
                                font_size=sp(13))
        self.search.bind(text=lambda *_: self.apply_filter())
        search_bar.add_widget(self.search)

        add_btn = Button(text="+", size_hint_x=None, width=dp(44),
                         background_color=ACCENT, font_size=sp(20))
        add_btn.bind(on_release=lambda *_: self.add_new())
        search_bar.add_widget(add_btn)
        root.add_widget(search_bar)

        self.list_area = BoxLayout(orientation="vertical", size_hint_y=None,
                                   spacing=dp(4), padding=(dp(4), dp(4)))
        self.list_area.bind(minimum_height=self.list_area.setter("height"))
        scroll = ScrollView()
        scroll.add_widget(self.list_area)
        root.add_widget(scroll)

        self.status_lbl = Label(text="", size_hint_y=None, height=dp(24),
                                color=(0.6, 0.6, 0.6, 1), font_size=sp(11))
        root.add_widget(self.status_lbl)

        self.add_widget(root)

    def set_user(self, login):
        self.user_lbl.text = login
        self.open_entity(ALL_ENTITIES[0])

    def logout(self, *_):
        self.manager.current = "login"

    def open_entity(self, entity):
        self.entity = entity
        self.title_lbl.text = entity.title
        self.search.text = ""
        self.reload()

    def reload(self):
        if self.entity is None:
            return
        try:
            self.columns, self.rows = db.query(self.entity.list_sql)
        except Exception as exc:
            show_msg("Ошибка", "Не удалось загрузить данные:\n{}".format(exc))
            return
        self.apply_filter()

    def apply_filter(self):
        if self.entity is None:
            return
        text = self.search.text.strip().lower()
        visible = [r for r in self.rows
                   if not text or text in " ".join(fmt(v) for v in r).lower()]
        self.render(visible)

    def render(self, visible):
        self.list_area.clear_widgets()
        status_idx = (self.columns.index(self.entity.status_column)
                      if self.entity.status_column in self.columns else None)

        for row in visible:
            card = BoxLayout(orientation="vertical", size_hint_y=None,
                             padding=(dp(8), dp(4)), spacing=dp(2))
            color = (0.15, 0.15, 0.15, 1)
            if status_idx is not None:
                color = STATUS_COLORS.get(str(row[status_idx]), (0.1, 0.35, 0.75, 1))

            head = BoxLayout(size_hint_y=None, height=dp(22))
            head.add_widget(Label(
                text="№{}".format(row[0]), bold=True, halign="left", valign="middle",
                color=(1, 1, 1, 1), font_size=sp(13)))
            if status_idx is not None:
                head.add_widget(Label(
                    text=str(row[status_idx]), halign="right", valign="middle",
                    color=color, bold=True, font_size=sp(12)))
            card.add_widget(head)

            for i, name in enumerate(self.columns):
                if i == 0 or i == status_idx:
                    continue
                val = fmt(row[i])
                if not val:
                    continue
                line = BoxLayout(size_hint_y=None, height=dp(18))
                line.add_widget(Label(
                    text=name + ":", size_hint_x=0.42, halign="left",
                    valign="middle", color=(0.7, 0.7, 0.7, 1), font_size=sp(11)))
                line.add_widget(Label(
                    text=val, size_hint_x=0.58, halign="left",
                    valign="middle", color=(0.95, 0.95, 0.95, 1), font_size=sp(11)))
                card.add_widget(line)

            btns = BoxLayout(size_hint_y=None, height=dp(32), spacing=dp(4))
            edit_btn = Button(text="Изменить", font_size=sp(11),
                              background_color=(0.2, 0.35, 0.6, 1))
            edit_btn.bind(on_release=lambda inst, rid=row[0]: self.edit_record(rid))
            btns.add_widget(edit_btn)
            del_btn = Button(text="Удалить", font_size=sp(11),
                             background_color=(0.6, 0.2, 0.2, 1))
            del_btn.bind(on_release=lambda inst, rid=row[0]: self.delete_record(rid))
            btns.add_widget(del_btn)
            card.add_widget(btns)

            card.bind(minimum_height=card.setter("height"))
            self.list_area.add_widget(card)

        text = "Записей: {}".format(len(visible))
        if self.entity.sum_column in self.columns:
            idx = self.columns.index(self.entity.sum_column)
            total = sum((r[idx] for r in visible if r[idx] is not None), Decimal(0))
            text += "  Сумма: {} руб.".format(fmt(Decimal(total)))
        self.status_lbl.text = text

    def add_new(self):
        RecordPopup(self.entity, None, self.reload).open()

    def edit_record(self, record_id):
        RecordPopup(self.entity, record_id, self.reload).open()

    def delete_record(self, record_id):
        ConfirmPopup("Удалить запись?", self._do_delete, record_id).open()

    def _do_delete(self, record_id):
        try:
            db.execute("DELETE FROM `{}` WHERE id = %s".format(self.entity.table),
                       (record_id,))
        except db.IntegrityError as exc:
            if exc.errno == 1451:
                show_msg("Удаление невозможно",
                         "На запись ссылаются другие данные.")
            else:
                show_msg("Ошибка", str(exc))
            return
        except Exception as exc:
            show_msg("Ошибка", str(exc))
            return
        self.reload()


class ConfirmPopup(Popup):
    def __init__(self, text, callback, arg):
        super().__init__(title="Подтверждение", size_hint=(0.9, 0.3))
        self.callback = callback
        self.arg = arg
        box = BoxLayout(orientation="vertical", padding=PAD, spacing=GAP)
        box.add_widget(Label(text=text, font_size=sp(13)))
        btns = BoxLayout(size_hint_y=None, height=BTN_H, spacing=dp(6))
        yes = Button(text="Да", background_color=ACCENT, font_size=sp(14))
        yes.bind(on_release=lambda *_: self._confirm())
        no = Button(text="Нет", font_size=sp(14))
        no.bind(on_release=lambda *_: self.dismiss())
        btns.add_widget(yes)
        btns.add_widget(no)
        box.add_widget(btns)
        self.content = box

    def _confirm(self, *_):
        self.dismiss()
        self.callback(self.arg)


# ---------- Форма ----------
class RecordPopup(Popup):
    def __init__(self, entity, record_id, on_save):
        super().__init__(
            title=("Изменить: " if record_id else "Добавить: ") + entity.item_name,
            size_hint=(0.95, 0.9))
        self.entity = entity
        self.record_id = record_id
        self.on_save = on_save
        self.widgets = {}
        self.lookup_ids = {}

        root = BoxLayout(orientation="vertical", padding=PAD, spacing=dp(4))
        scroll = ScrollView()
        form = BoxLayout(orientation="vertical", size_hint_y=None,
                         spacing=dp(4))
        form.bind(minimum_height=form.setter("height"))

        for field in entity.fields:
            caption = field.caption + (" *" if field.required else "")
            form.add_widget(Label(text=caption, size_hint_y=None, height=LABEL_H,
                                  halign="left", color=(0.8, 0.8, 0.8, 1),
                                  font_size=sp(12)))
            w = self._make_widget(field)
            form.add_widget(w)
            self.widgets[field.column] = w

        scroll.add_widget(form)
        root.add_widget(scroll)

        btns = BoxLayout(size_hint_y=None, height=BTN_H, spacing=dp(6))
        cancel = Button(text="Отмена", font_size=sp(13))
        cancel.bind(on_release=lambda *_: self.dismiss())
        save = Button(text="Сохранить", background_color=ACCENT, font_size=sp(13))
        save.bind(on_release=lambda *_: self.save())
        btns.add_widget(cancel)
        btns.add_widget(save)
        root.add_widget(btns)

        self.content = root

        if record_id is not None:
            self._load()

    def _make_widget(self, field):
        if field.kind == "multiline":
            w = TextInput(multiline=True, size_hint_y=None, height=dp(70),
                          font_size=sp(13))
        elif field.kind == "int":
            w = TextInput(text=str(int(field.default)), multiline=False,
                          input_filter="int", size_hint_y=None, height=INPUT_H,
                          font_size=sp(13))
        elif field.kind == "decimal":
            w = TextInput(text=str(field.default), multiline=False,
                          input_filter="float", size_hint_y=None, height=INPUT_H,
                          font_size=sp(13))
        elif field.kind == "date":
            w = TextInput(text=date.today().strftime("%d.%m.%Y"),
                          multiline=False, size_hint_y=None, height=INPUT_H,
                          font_size=sp(13))
        elif field.kind == "date_optional":
            w = TextInput(text="", multiline=False, size_hint_y=None,
                          height=INPUT_H, hint_text="ДД.ММ.ГГГГ",
                          font_size=sp(13))
        elif field.kind == "lookup":
            try:
                _, rows = db.query(field.lookup_sql)
            except Exception as exc:
                show_msg("Ошибка", "Справочник не загружен:\n{}".format(exc))
                rows = []
            self.lookup_ids[field.column] = [r[0] for r in rows]
            w = Spinner(text="", values=[str(r[1]) for r in rows],
                        size_hint_y=None, height=INPUT_H, font_size=sp(13))
        else:
            w = TextInput(multiline=False, size_hint_y=None, height=INPUT_H,
                          font_size=sp(13))
        return w

    def _load(self):
        try:
            columns, rows = db.query(
                "SELECT * FROM `{}` WHERE id = %s".format(self.entity.table),
                (self.record_id,))
        except Exception as exc:
            show_msg("Ошибка", str(exc))
            self.dismiss()
            return
        if not rows:
            show_msg("Ошибка", "Запись не найдена.")
            self.dismiss()
            return
        record = dict(zip(columns, rows[0]))

        for field in self.entity.fields:
            value = record.get(field.column)
            w = self.widgets[field.column]
            if value is None:
                continue
            if field.kind == "lookup":
                ids = self.lookup_ids[field.column]
                if value in ids:
                    w.text = w.values[ids.index(value)]
            elif field.kind in ("multiline", "int", "decimal"):
                w.text = str(value)
            else:
                w.text = fmt(value)

    def _warn(self, text):
        show_msg("Проверьте данные", text)

    def collect(self):
        values = {}
        for f in self.entity.fields:
            w = self.widgets[f.column]
            raw = w.text.strip()
            name = "«{}»".format(f.caption.split(" (")[0])

            if f.kind in ("text", "multiline"):
                if not raw:
                    if f.required:
                        self._warn("Поле {} обязательно.".format(name)); return None
                    values[f.column] = None
                elif len(raw) > f.max_length:
                    self._warn("Поле {}: максимум {} символов.".format(name, f.max_length)); return None
                else:
                    values[f.column] = raw

            elif f.kind == "int":
                try:
                    number = int(raw)
                except ValueError:
                    self._warn("Поле {} должно быть целым.".format(name)); return None
                if not f.minimum <= number <= f.maximum:
                    self._warn("Поле {}: от {} до {}.".format(name, f.minimum, f.maximum)); return None
                values[f.column] = number

            elif f.kind == "decimal":
                try:
                    number = Decimal(raw.replace(",", ".").replace(" ", ""))
                except InvalidOperation:
                    self._warn("Поле {} должно быть числом.".format(name)); return None
                if not f.minimum <= number <= f.maximum:
                    self._warn("Поле {}: от {} до {}.".format(name, f.minimum, f.maximum)); return None
                values[f.column] = number.quantize(Decimal("0.01"))

            elif f.kind in ("date", "date_optional"):
                if not raw:
                    if f.kind == "date":
                        self._warn("Поле {} обязательно.".format(name)); return None
                    values[f.column] = None
                else:
                    try:
                        values[f.column] = datetime.strptime(raw, "%d.%m.%Y").date()
                    except ValueError:
                        self._warn("Поле {}: формат ДД.ММ.ГГГГ.".format(name)); return None

            elif f.kind == "lookup":
                text = w.text
                if not text or text not in w.values:
                    if f.required:
                        self._warn("Выберите значение в поле {}.".format(name)); return None
                    values[f.column] = None
                else:
                    values[f.column] = self.lookup_ids[f.column][w.values.index(text)]

        if self.entity.validate is not None:
            error = self.entity.validate(values)
            if error:
                self._warn(error); return None
        return values

    def save(self, *_):
        values = self.collect()
        if values is None:
            return

        columns = [f.column for f in self.entity.fields]
        params = [values[c] for c in columns]

        if self.record_id is None:
            sql = "INSERT INTO `{}` ({}) VALUES ({})".format(
                self.entity.table,
                ", ".join("`{}`".format(c) for c in columns),
                ", ".join(["%s"] * len(columns)))
        else:
            sql = "UPDATE `{}` SET {} WHERE id = %s".format(
                self.entity.table,
                ", ".join("`{}` = %s".format(c) for c in columns))
            params.append(self.record_id)

        try:
            db.execute(sql, params)
        except db.IntegrityError as exc:
            if exc.errno == 1062:
                self._warn("Такая запись уже существует (например, госномер).")
            else:
                self._warn("Не удалось сохранить:\n{}".format(exc))
            return
        except Exception as exc:
            self._warn("Не удалось сохранить:\n{}".format(exc))
            return

        self.dismiss()
        self.on_save()


class AutoserviceApp(App):
    def build(self):
        self.title = "Автосервис"
        Window.clearcolor = (0.13, 0.145, 0.17, 1)
        Window.size = (360, 640)

        sm = ScreenManager()
        sm.add_widget(LoginScreen(name="login"))
        sm.add_widget(MainScreen(name="main"))
        sm.current = "login"
        return sm


if __name__ == "__main__":
    AutoserviceApp().run()