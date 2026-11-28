# ASTEROIDS — Space Arcade

2D-аркада на Python + Pygame. Космический корабль, астероиды, взрывы и неоновое меню.

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)
![Pygame](https://img.shields.io/badge/Pygame-2.5+-green?logo=python)
![License](https://img.shields.io/badge/License-MIT-yellow)

## Скриншоты

| Меню | Игра | Game Over |
|------|------|-----------|
| ![Menu](assets/splash.png) | ![Game](assets/gameplay.png) | ![Over](assets/gameover.png) |

## Возможности

- Динамическое звёздное небо с мерцанием
- Корабль из изображения (`ship.png`) с fallback на треугольник
- Астероиды — процедурные многоугольники или изображение (`asteroid.png`)
- Фон из `cosmos.jpg` с плавным скроллингом
- Анимация двигателя и взрывов
- Тороидальная физика (объекты выходят с противоположной стороны)
- Неоновая заставка с пульсирующей кнопкой
- HUD: счёт и жизни в реальном времени

## Управление

| Клавиша | Действие |
|---------|----------|
| `←` / `→` | Вращение корабля |
| `↑` | Двигатель (ускорение) |
| `Space` | Выстрел |
| `ЛКМ` по меню | Начать игру |
| `ЛКМ` на Game Over | В меню |
| `Esc` | Выход |

## Установка

```bash
# Клонируйте репозиторий
git clone https://github.com/ВАШ_НИК/asteroids.git
cd asteroids

# Установите зависимости
python -m pip install pygame-ce

# Запустите
python main.py

