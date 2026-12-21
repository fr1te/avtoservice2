class Field:
    def __init__(self, column, caption, kind, required=False, lookup_sql=None,
                 minimum=0, maximum=1000000, default=0, max_length=100):
        self.column = column
        self.caption = caption
        self.kind = kind
        self.required = required
        self.lookup_sql = lookup_sql
        self.minimum = minimum
        self.maximum = maximum
        self.default = default
        self.max_length = max_length


class Entity:
    def __init__(self, title, item_name, table, list_sql, fields,
                 status_column=None, sum_column=None, validate=None):
        self.title = title
        self.item_name = item_name
        self.table = table
        self.list_sql = list_sql
        self.fields = fields
        self.status_column = status_column
        self.sum_column = sum_column
        self.validate = validate


def _lookup(table):
    return "SELECT id, name FROM {} ORDER BY id".format(table)


def _validate_order(values):
    received, issued = values["received_date"], values["issued_date"]
    if issued is not None and issued < received:
        return "Дата выдачи не может быть раньше даты приёма."
    return None


ORDERS = Entity(
    title="Заказ-наряды",
    item_name="заказ-наряд",
    table="orders",
    status_column="Статус",
    sum_column="Стоимость, руб.",
    list_sql="""
        SELECT o.id AS `Код`,
               CONCAT(c.brand, ' ', c.model, ' (', c.plate, ')') AS `Автомобиль`,
               c.owner AS `Клиент`,
               m.full_name AS `Мастер`,
               w.name AS `Вид работ`,
               o.description AS `Описание`,
               o.received_date AS `Дата приёма`,
               o.issued_date AS `Дата выдачи`,
               o.cost AS `Стоимость, руб.`,
               s.name AS `Статус`
        FROM orders o
        JOIN cars c            ON c.id = o.car_id
        JOIN masters m         ON m.id = o.master_id
        JOIN work_types w      ON w.id = o.work_type_id
        JOIN order_statuses s  ON s.id = o.status_id
        ORDER BY o.id DESC
    """,
    fields=[
        Field("car_id", "Автомобиль", "lookup", required=True,
              lookup_sql="SELECT id, CONCAT(brand, ' ', model, ' (', plate, ') - ', owner) "
                         "FROM cars ORDER BY brand, model"),
        Field("master_id", "Мастер", "lookup", required=True,
              lookup_sql="SELECT id, full_name FROM masters ORDER BY full_name"),
        Field("work_type_id", "Вид работ", "lookup", required=True, lookup_sql=_lookup("work_types")),
        Field("description", "Описание работ", "multiline", max_length=300),
        Field("received_date", "Дата приёма (ДД.ММ.ГГГГ)", "date", required=True),
        Field("issued_date", "Дата выдачи (ДД.ММ.ГГГГ)", "date_optional"),
        Field("cost", "Стоимость, руб.", "decimal", maximum=10000000),
        Field("status_id", "Статус", "lookup", required=True, lookup_sql=_lookup("order_statuses")),
    ],
    validate=_validate_order,
)

CARS = Entity(
    title="Автомобили",
    item_name="автомобиль",
    table="cars",
    list_sql="""
        SELECT c.id AS `Код`, c.brand AS `Марка`, c.model AS `Модель`,
               b.name AS `Тип кузова`, c.year AS `Год выпуска`,
               e.name AS `Двигатель`, c.plate AS `Госномер`,
               c.mileage AS `Пробег, км`, c.owner AS `Владелец`,
               c.phone AS `Телефон владельца`
        FROM cars c
        JOIN body_types b   ON b.id = c.body_type_id
        JOIN engine_types e ON e.id = c.engine_type_id
        ORDER BY c.brand, c.model
    """,
    fields=[
        Field("brand", "Марка", "text", required=True, max_length=50),
        Field("model", "Модель", "text", required=True, max_length=50),
        Field("body_type_id", "Тип кузова", "lookup", required=True, lookup_sql=_lookup("body_types")),
        Field("year", "Год выпуска", "int", minimum=1950, maximum=2100, default=2015),
        Field("engine_type_id", "Двигатель", "lookup", required=True, lookup_sql=_lookup("engine_types")),
        Field("plate", "Госномер", "text", required=True, max_length=15),
        Field("mileage", "Пробег, км", "int", maximum=2000000),
        Field("owner", "Владелец", "text", required=True),
        Field("phone", "Телефон владельца", "text", max_length=20),
    ],
)

MASTERS = Entity(
    title="Мастера",
    item_name="мастера",
    table="masters",
    list_sql="""
        SELECT m.id AS `Код`, m.full_name AS `ФИО`, m.experience AS `Стаж, лет`,
               s.name AS `Специализация`, m.phone AS `Телефон`
        FROM masters m
        JOIN specializations s ON s.id = m.specialization_id
        ORDER BY m.full_name
    """,
    fields=[
        Field("full_name", "ФИО", "text", required=True),
        Field("experience", "Стаж работы, лет", "int", maximum=60, default=1),
        Field("specialization_id", "Специализация", "lookup", required=True,
              lookup_sql=_lookup("specializations")),
        Field("phone", "Телефон", "text", max_length=20),
    ],
)

ALL_ENTITIES = [ORDERS, CARS, MASTERS]