CREATE DATABASE application;
CREATE TABLE users(
    id SERIAL PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    group_name VARCHAR(20) NOT NULL,
    phone VARCHAR(20) NOT NULL UNIQUE,
    birth_year INTEGER NOT NULL CHECK (birth_year BETWEEN 1950 and 2015)
);
CREATE TABLE admin(
    id SERIAL PRIMARY KEY,
    admin_id INTEGER NOT NULL REFERENCES users(id),
    status VARCHAR(20) NOT NULL DEFAULT 'new', CHECK (status IN ('new', 'in review', 'declined', 'Approved')),
    staff_comment TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT now(),
    decision_date TIMESTAMP
);


INSERT INTO users(full_name, group_name, phone, birth_year)
VALUES("Иван Долбаебов Долбаеб", "дик-2103", "+7-902-123-43-53", "21.11.2000")