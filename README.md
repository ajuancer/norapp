# Norapp

A simple, easy-to-use microservice for full organization management

## Deployment
### Credentials
Before running anything, your environment variables must be securely set. Navigate to the `.envs/.production/` directory.
*   Update `.django` with your domain names (`DJANGO_ALLOWED_HOSTS`), and secret keys settings.
*   Update `.postgres` with your secure database credentials.


### Build and Spin Up the Containers
Pull your latest code via Git, then run the build and up commands:
```bash
# 1. Build the images (this installs Python packages and sets up containers)
docker compose -f docker-compose.production.yml build

# 2. Start the containers in detached mode (running in the background)
docker compose -f docker-compose.production.yml up -d
```

### Make the database migrations
```
docker compose -f docker-compose.local.yml run --rm django python manage.py makemigrations
docker compose -f docker-compose.local.yml run --rm django python manage.py migrate
```

### Create users
You can create super users running a temporal docker container of the django app. In fact, this approach will be used for all the operations done related to the django app.
```
docker compose -f docker-compose.local.yml run --rm django python manage.py createsuperuser
```
I also added a script for normal users
```
docker compose -f docker-compose.local.yml run --rm django python manage.py createuser
```
### Initial database data
I have created two commands to register the current activities that are offered by the organization. Please check that the prices match the real value.
```
docker compose -f docker-compose.local.yml run --rm django python manage.py populate_nora_activities
docker compose -f docker-compose.local.yml run --rm django python manage.py populate_nora_prices
```

### Proxy reload
Remmeber reloading the container when applying changes to the proxy like server names or certificates:
```
docker compose -f docker-compose.production.yml restart traefik
```
The config lives in the production envs, but you may also need to modify some settings in the `traefik.yml`

### Logs
You can access the logs of each container ie:
```
docker compose .\docker-compose.production.yml logs traefik
```

### Backups
Can be generated with:
```
docker compose -f docker-compose.production.yml exec postgres backup
```

And listed with
```
docker compose -f production.yml exec postgres backups
```

To restore one specific:
```
docker compose -f production.yml exec postgres restore backup_2026_05_03T11_45_55.sql.gz
```

You may consider using chron to make automatic backups.
