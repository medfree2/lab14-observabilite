# PHP-FPM et nginx sont deux cibles et deux conteneurs distincts.
FROM php:8.4-fpm-alpine AS php-base
RUN apk add --no-cache libzip libxml2 oniguruma fcgi && apk add --no-cache --virtual .build-deps $PHPIZE_DEPS libzip-dev libxml2-dev oniguruma-dev && docker-php-ext-install pdo_mysql mbstring dom xml zip opcache && apk del .build-deps
WORKDIR /var/www/html
FROM php-base AS build
COPY --from=composer:2 /usr/bin/composer /usr/local/bin/composer
COPY composer.json composer.lock ./
RUN composer install --no-dev --no-scripts --no-interaction --prefer-dist
COPY . .
RUN composer dump-autoload --no-dev --optimize && php artisan l5-swagger:generate
FROM php-base AS php
COPY --from=build --chown=www-data:www-data /var/www/html /var/www/html
RUN mkdir -p storage/framework/cache/data storage/framework/sessions storage/framework/views bootstrap/cache && chown -R www-data:www-data storage bootstrap/cache
COPY docker/opcache.ini /usr/local/etc/php/conf.d/opcache-prod.ini
USER www-data
EXPOSE 9000
CMD ["php-fpm"]
FROM nginx:alpine AS nginx
COPY docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /var/www/html/public /var/www/html/public
EXPOSE 80
HEALTHCHECK --interval=10s CMD wget -q -O - http://127.0.0.1/api/health || exit 1
