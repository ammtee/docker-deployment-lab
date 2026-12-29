-- Runs once, the first time the MySQL volume is created.
CREATE TABLE IF NOT EXISTS tickets (
  id         INT AUTO_INCREMENT PRIMARY KEY,
  title      VARCHAR(200) NOT NULL,
  requester  VARCHAR(100) NOT NULL,
  priority   ENUM('P1','P2','P3','P4') NOT NULL DEFAULT 'P3',
  status     ENUM('open','in_progress','resolved','closed') NOT NULL DEFAULT 'open',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_status (status)
);

INSERT INTO tickets (title, requester, priority, status) VALUES
  ('Cannot connect to office Wi-Fi', 'Front desk', 'P3', 'resolved'),
  ('Shared printer on 2nd floor offline', 'Accounts', 'P2', 'open');
