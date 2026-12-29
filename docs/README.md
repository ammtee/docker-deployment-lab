# Test results

[test-run.txt](test-run.txt) is the output of running the stack on a fresh Ubuntu 24.04 EC2 instance (t3.micro) on 29 Dec 2026: build, health checks, creating a ticket through Nginx, a restart to prove the data survives, and a check that MySQL is not reachable from the host. The server was terminated afterwards.
