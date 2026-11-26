# Транслятор учебного конфигурационного языка в XML (вариант 16)

## 1. Общее описание

Инструмент командной строки, который переводит текст на учебном
конфигурационном языке в XML. Текст принимается из стандартного ввода,
результат записывается в файл, путь к которому задан ключом `-o`.
Синтаксические ошибки и ошибки вычисления выводятся в стандартный поток
ошибок с номером строки, программа завершается с кодом 1, а выходной
файл не создаётся.

Язык реализации — Python 3. Синтаксический разбор выполняется
специализированной библиотекой **pyparsing**: каждое правило языка
описано элементом грамматики (`src/grammar.py`), а действия разбора
строят синтаксическое дерево (`src/nodes.py`). Константы вычисляются на
этапе трансляции (`src/evaluator.py`), после чего результат записывается
в XML (`src/xml_writer.py`).

```
stdin --> pyparsing (grammar.py) --> дерево (nodes.py)
      --> вычисление констант (evaluator.py)
      --> XML (xml_writer.py) --> файл из ключа -o
```

## 2. Описание языка и функций

### Конструкции языка

| Конструкция | Синтаксис | Пример |
|---|---|---|
| Однострочный комментарий | `\|\|` до конца строки | `\|\| настройки датчика` |
| Многострочный комментарий | `=begin` ... `=cut` | см. примеры ниже |
| Число | `[+-]?\d+\.?\d*[eE][+-]?\d+` | `1e3`, `-2.5E-3`, `+1E+2`, `3.e2` |
| Массив | `list( значение, значение, ... )` | `list( 1e0, 2e0 )` |
| Словарь | `begin имя := значение; ... end` | `begin mass := 2e0; end` |
| Имя | `[a-zA-Z]+` | `samplingHz` |
| Объявление константы | `(define имя значение);` | `(define g 9.81e0);` |
| Вычисление константы | `#{имя}` | `#{g}` |

Значение — число, массив, словарь или `#{имя}`. Массивы и словари
вкладываются друг в друга на любую глубину, пустой массив — `list()`,
пустой словарь — `begin end`. Каждый элемент словаря завершается `;`.

Экспонента в числе обязательна: `42` и `1.5` — синтаксические ошибки,
правильно `4.2e1` и `1.5e0`. Имена состоят только из латинских букв;
слово `end` закрывает словарь и поэтому не может быть именем
(`list`, `begin`, `define` — могут).

Файл конфигурации — последовательность объявлений констант и значений.
Объявления в XML не попадают; каждое значение верхнего уровня становится
отдельным элементом `<value>`.

### Константы

`(define имя значение);` вычисляет значение на этапе трансляции и
запоминает его. `#{имя}` подставляет значение константы в любое место,
где допустимо значение, — в словарь, массив или другую константу.
Константой может быть число, массив или словарь. Константу можно
использовать только после объявления.

```
(define g 9.81e0);
(define sensor begin resolution := 1.0e-3; end);
(define alias #{g});
begin
    gravity := #{alias};
    sensors := list( #{sensor}, #{sensor} );
end
```

### Формат XML

```xml
<?xml version="1.0" encoding="UTF-8"?>
<config>
  <value type="dict">
    <gravity type="number">9.81e0</gravity>
    <sensors type="array">
      <item type="dict">
        <resolution type="number">1.0e-3</resolution>
      </item>
      <item type="dict">
        <resolution type="number">1.0e-3</resolution>
      </item>
    </sensors>
  </value>
</config>
```

- `<config>` — корневой элемент;
- `<value>` — значение верхнего уровня;
- элемент словаря называется по имени ключа;
- элемент массива — `<item>`;
- атрибут `type` — тип значения: `number`, `array` или `dict`;
- число записывается так, как оно записано в исходном тексте.

### Ошибки

| Ошибка | Пример | Сообщение |
|---|---|---|
| Нет `;` в словаре | `begin a := 1e0 end` | `syntax error: line 1, column 16: Expected ';'` и указатель `^` |
| Число без экспоненты | `42` | `syntax error: line 1, column 1: Expected value or (define name value);` |
| Лишняя запятая в массиве | `list(1e0,)` | `syntax error: line 1, column 9: Expected ')'` |
| Нет `;` после объявления | `(define a 1e0)` | `syntax error: line 1, column 15: Expected ';'` |
| Неизвестная константа | `#{x}` | `error: line 1: constant 'x' is not defined` |
| Повторное объявление | `(define a 1e0); (define a 2e0);` | `constant 'a' is already defined` |
| Повтор ключа в словаре | `begin a := 1e0; a := 2e0; end` | `duplicate key 'a' in dictionary` |
| Нет ключа `-o` | | `the following arguments are required: -o/--output` (код 2) |
| Нельзя записать файл | `-o no_dir/out.xml` | `cannot write no_dir/out.xml: No such file or directory` |

### Модули и функции

| Модуль | Функции |
|---|---|
| `grammar.py` | `make_number`, `make_name`, `make_array`, `make_dictionary`, `make_reference`, `make_definition` — правила pyparsing; `build_grammar` — грамматика файла с комментариями; `parse(text)` — разбор текста в дерево |
| `nodes.py` | узлы дерева: `Number`, `Array`, `Entry`, `Dictionary`, `Definition`, `Reference` |
| `evaluator.py` | `Evaluator.run` — выполнение объявлений и вычисление значений; `define` — объявление константы; `lookup` — вычисление `#{имя}`; `TranslationError` — ошибка с номером строки |
| `xml_writer.py` | `to_xml(values)` — XML-документ; `fill` — запись значения в элемент |
| `main.py` | `translate(text)` — текст в XML; `parse_args` — ключ `-o`; `main` — чтение stdin, запись файла, обработка ошибок |

## 3. Установка, запуск и тесты

Нужен Python 3.9+ и библиотека pyparsing:

```
pip install -r requirements.txt
```

Запуск (конфигурация из файла через перенаправление ввода):

```
run.bat -o out.xml < examples\physics_lab.conf          Windows
./run.sh -o out.xml < examples/physics_lab.conf         Linux/macOS
python src/main.py --output out.xml < examples/satellite.conf
```

| Ключ | Описание |
|---|---|
| `-o`, `--output` | путь к выходному XML-файлу (обязательный) |
| `-h`, `--help` | справка |

Тесты (покрывают все конструкции языка, их вложенность и ошибки):

```
python -m unittest discover -s tests -v
```

| Файл | Что проверяется |
|---|---|
| `tests/test_grammar.py` | числа, массивы, словари и их вложенность, оба вида комментариев, позиции синтаксических ошибок |
| `tests/test_evaluator.py` | объявление и вычисление констант во вложенных массивах и словарях, ошибки |
| `tests/test_translator.py` | структура XML, примеры из `examples`, запуск программы со вводом из stdin и записью в файл |

## 4. Примеры использования

### Пример 1. Лабораторная установка (физика)

`examples/physics_lab.conf`:

```
=begin
Конфигурация лабораторной установки
для измерения ускорения свободного падения
=cut
(define g 9.81e0);              || м/с2, табличное значение
(define temperature 2.93e2);    || К, 20 градусов Цельсия
(define sensor begin
    resolution := 1.0e-3;
    samplingHz := 1e3;
end);

begin
    experiment := begin
        repeats := 1e1;
        heightsM := list( 5.0e-1, 1.0e0, 1.5e0, 2.0e0 );
        expected := #{g};
        roomKelvin := #{temperature};
    end;
    sensors := list(
        #{sensor},
        begin resolution := 5.0e-4; samplingHz := 2e3; end
    );
    calibration := begin
        offsets := list( list( 0e0, 1.2e-3 ), list( -3.5E-4, 0e0 ) );
        maxError := 2.5e-2;
    end;
end
```

`run.bat -o physics_lab.xml < examples\physics_lab.conf` (полный
результат — `examples/physics_lab.xml`):

```xml
<?xml version="1.0" encoding="UTF-8"?>
<config>
  <value type="dict">
    <experiment type="dict">
      <repeats type="number">1e1</repeats>
      <heightsM type="array">
        <item type="number">5.0e-1</item>
        <item type="number">1.0e0</item>
        <item type="number">1.5e0</item>
        <item type="number">2.0e0</item>
      </heightsM>
      <expected type="number">9.81e0</expected>
      <roomKelvin type="number">2.93e2</roomKelvin>
    </experiment>
    <sensors type="array">
      <item type="dict">
        <resolution type="number">1.0e-3</resolution>
        <samplingHz type="number">1e3</samplingHz>
      </item>
      ...
    </sensors>
    ...
  </value>
</config>
```

### Пример 2. Бортовой компьютер спутника (космическая техника)

`examples/satellite.conf`:

```
|| Конфигурация бортового компьютера малого спутника
(define earthRadius 6.371e6);   || м
(define orbitHeight 5.5e5);     || м, низкая околоземная орбита
(define antenna begin
    frequencyHz := 4.37e8;
    powerW := 2e0;
end);

begin
    orbit := begin
        heightM := #{orbitHeight};
        planetRadiusM := #{earthRadius};
        inclinationDeg := 9.76e1;
        periodS := 5.7e3;
    end;
    radio := begin
        main := #{antenna};
        backup := #{antenna};
        sessionsPerDay := 4e0;
    end;
=begin
Солнечные панели: мощность каждой панели в ваттах
и пороги заряда аккумулятора
=cut
    power := begin
        panelsW := list( 7.5e0, 7.5e0, 7.5e0, 7.5e0 );
        battery := begin minCharge := 2.0e-1; maxCharge := 9.5e-1; end;
    end;
end
```

`run.bat -o satellite.xml < examples\satellite.conf` (полный результат —
`examples/satellite.xml`):

```xml
<?xml version="1.0" encoding="UTF-8"?>
<config>
  <value type="dict">
    <orbit type="dict">
      <heightM type="number">5.5e5</heightM>
      <planetRadiusM type="number">6.371e6</planetRadiusM>
      <inclinationDeg type="number">9.76e1</inclinationDeg>
      <periodS type="number">5.7e3</periodS>
    </orbit>
    <radio type="dict">
      <main type="dict">
        <frequencyHz type="number">4.37e8</frequencyHz>
        <powerW type="number">2e0</powerW>
      </main>
      ...
    </radio>
    ...
  </value>
</config>
```

### Пример 3. Сообщение об ошибке

```
> echo begin a := 1e0 end | run.bat -o out.xml
syntax error: line 1, column 16: Expected ';'
  begin a := 1e0 end
                 ^
```

## Структура репозитория

```
src/          исходный код транслятора
tests/        модульные тесты
examples/     примеры конфигураций и результаты в XML
run.bat       запуск в Windows
run.sh        запуск в Linux/macOS
requirements.txt
```
