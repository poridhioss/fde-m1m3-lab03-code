CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE orders (
    id SERIAL PRIMARY KEY,
    user_id INT NOT NULL REFERENCES users(id),
    total_cents INT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now()
);

INSERT INTO users (email)
SELECT 'user' || g || '@example.com'
FROM generate_series(1, 1000) g;

INSERT INTO orders (user_id, total_cents)
SELECT (random() * 999 + 1)::int, (random() * 50000)::int
FROM generate_series(1, 1000);
