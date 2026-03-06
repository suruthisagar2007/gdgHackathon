@echo off
REM XAMPP MySQL Helper - Use instead of mysql command

setlocal enabledelayedexpansion

set MYSQL_BIN=C:\xampp\mysql\bin\mysql.exe

if not exist "!MYSQL_BIN!" (
  echo MySQL not found at: !MYSQL_BIN!
  echo Make sure XAMPP MySQL is running
  exit /b 1
)

REM Pass all arguments to MySQL
"!MYSQL_BIN!" -u root %*
