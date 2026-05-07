import psycopg2
from faker import Faker
import random
from tabulate import tabulate

DB_HOST = "localhost"
DB_NAME = "hr_department"
DB_USER = "myuser"
DB_PASS = "mypassword"

fake = Faker('uk_UA')

def get_connection():
    return psycopg2.connect(host=DB_HOST, database=DB_NAME, user=DB_USER, password=DB_PASS)

def create_tables(cursor):
    cursor.execute("""
        DROP TABLE IF EXISTS project_executions, projects, employees, departments, positions CASCADE;

        CREATE TABLE departments (
            dept_id SERIAL PRIMARY KEY,
            dept_name VARCHAR(50) NOT NULL,
            phone VARCHAR(20),
            room_num INT CHECK (room_num BETWEEN 701 AND 710)
        );

        CREATE TABLE positions (
            pos_id SERIAL PRIMARY KEY,
            title VARCHAR(50) NOT NULL,
            salary NUMERIC(10, 2) NOT NULL,
            bonus_pct NUMERIC(5, 2) NOT NULL
        );

        CREATE TABLE employees (
            emp_id SERIAL PRIMARY KEY,
            last_name VARCHAR(50) NOT NULL,
            first_name VARCHAR(50) NOT NULL,
            middle_name VARCHAR(50),
            address TEXT,
            phone VARCHAR(20),
            education VARCHAR(20) CHECK (education IN ('спеціальна', 'середня', 'вища')),
            dept_id INT REFERENCES departments(dept_id),
            pos_id INT REFERENCES positions(pos_id)
        );

        CREATE TABLE projects (
            proj_id SERIAL PRIMARY KEY,
            title VARCHAR(100) NOT NULL,
            deadline DATE,
            funding NUMERIC(12, 2)
        );

        CREATE TABLE project_executions (
            exec_id SERIAL PRIMARY KEY,
            proj_id INT REFERENCES projects(proj_id),
            dept_id INT REFERENCES departments(dept_id),
            start_date DATE
        );
    """)

def populate_data(cursor):
    departments = ['програмування', 'дизайну', 'інформаційних технологій']
    for dept in departments:
        cursor.execute("INSERT INTO departments (dept_name, phone, room_num) VALUES (%s, %s, %s)",
                       (dept, fake.phone_number()[:20], random.randint(701, 710)))

    positions = [('інженер', 25000.00, 10.0), ('редактор', 18000.00, 5.0), ('програміст', 45000.00, 15.0)]
    for pos in positions:
        cursor.execute("INSERT INTO positions (title, salary, bonus_pct) VALUES (%s, %s, %s)", pos)

    education_levels = ['спеціальна', 'середня', 'вища']
    for _ in range(17):
        cursor.execute("""
            INSERT INTO employees (last_name, first_name, middle_name, address, phone, education, dept_id, pos_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            fake.last_name(), fake.first_name(), fake.middle_name(), fake.address(),
            fake.phone_number()[:20], random.choice(education_levels),
            random.randint(1, 3), random.randint(1, 3)
        ))

    for _ in range(8):
        cursor.execute("""
            INSERT INTO projects (title, deadline, funding)
            VALUES (%s, %s, %s)
        """, (fake.catch_phrase(), fake.future_date(end_date="+1y"), round(random.uniform(50000, 500000), 2)))

    for proj_id in range(1, 9):
        cursor.execute("""
            INSERT INTO project_executions (proj_id, dept_id, start_date)
            VALUES (%s, %s, %s)
        """, (proj_id, random.randint(1, 3), fake.past_date(start_date="-1y")))

def run_queries(cursor):
    print("\n1. Робітники з окладом > 2000 грн")
    cursor.execute("""
        SELECT e.last_name, e.first_name, p.title, p.salary 
        FROM employees e JOIN positions p ON e.pos_id = p.pos_id 
        WHERE p.salary > 2000 ORDER BY e.last_name ASC;
    """)
    print(tabulate(cursor.fetchall(), headers=['Прізвище', 'Ім\'я', 'Посада', 'Оклад'], tablefmt='grid'))

    print("\n2. Середня зарплатня в кожному відділі")
    cursor.execute("""
        SELECT d.dept_name, ROUND(AVG(p.salary), 2) AS avg_salary 
        FROM employees e 
        JOIN departments d ON e.dept_id = d.dept_id 
        JOIN positions p ON e.pos_id = p.pos_id 
        GROUP BY d.dept_name;
    """)
    print(tabulate(cursor.fetchall(), headers=['Відділ', 'Середня ЗП'], tablefmt='grid'))

    print("\n3. Проекти, які виконуються у відділі 'програмування' (запит з параметром)")
    target_dept = 'програмування'
    cursor.execute("""
        SELECT pr.title, pr.deadline, pr.funding 
        FROM projects pr 
        JOIN project_executions pe ON pr.proj_id = pe.proj_id 
        JOIN departments d ON pe.dept_id = d.dept_id 
        WHERE d.dept_name = %s;
    """, (target_dept,))
    print(tabulate(cursor.fetchall(), headers=['Назва проекту', 'Дедлайн', 'Фінансування'], tablefmt='grid'))

    print("\n4. Кількість працівників у кожному відділі")
    cursor.execute("""
        SELECT d.dept_name, COUNT(e.emp_id) 
        FROM departments d LEFT JOIN employees e ON d.dept_id = e.dept_id 
        GROUP BY d.dept_name;
    """)
    print(tabulate(cursor.fetchall(), headers=['Відділ', 'К-ть працівників'], tablefmt='grid'))

    print("\n5. Розмір премії для кожного співробітника (обчислювальне поле)")
    cursor.execute("""
        SELECT e.last_name, e.first_name, p.salary, p.bonus_pct, 
               ROUND((p.salary * p.bonus_pct / 100), 2) AS bonus_amount 
        FROM employees e JOIN positions p ON e.pos_id = p.pos_id;
    """)
    print(tabulate(cursor.fetchall(), headers=['Прізвище', 'Ім\'я', 'Оклад', '% Премії', 'Сума премії'], tablefmt='grid'))

    print("\n6. Кількість робітників за освітою у кожному відділі (перехресний запит)")
    cursor.execute("""
        SELECT d.dept_name,
               SUM(CASE WHEN e.education = 'спеціальна' THEN 1 ELSE 0 END) AS special_edu,
               SUM(CASE WHEN e.education = 'середня' THEN 1 ELSE 0 END) AS secondary_edu,
               SUM(CASE WHEN e.education = 'вища' THEN 1 ELSE 0 END) AS higher_edu
        FROM departments d
        LEFT JOIN employees e ON d.dept_id = e.dept_id
        GROUP BY d.dept_name;
    """)
    print(tabulate(cursor.fetchall(), headers=['Відділ', 'Спеціальна', 'Середня', 'Вища'], tablefmt='grid'))

if __name__ == "__main__":
    conn = get_connection()
    conn.autocommit = True
    cursor = conn.cursor()
    
    print("Створення таблиць...")
    create_tables(cursor)
    print("Генерація даних...")
    populate_data(cursor)
    print("Виконання запитів...")
    run_queries(cursor)
    
    cursor.close()
    conn.close()