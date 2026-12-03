CREATE TABLE customers (
    id integer PRIMARY KEY,
    name text NOT NULL
);

INSERT INTO customers (id, name) VALUES
    (1, 'Avery'),
    (2, 'Jordan');

CREATE TABLE orders (
    id integer PRIMARY KEY,
    customer_id integer NOT NULL REFERENCES customers(id),
    total_cents integer NOT NULL
);

INSERT INTO orders (id, customer_id, total_cents) VALUES
    (101, 1, 2500),
    (102, 1, 1250),
    (103, 2, 4999);
