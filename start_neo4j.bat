@echo off
set "JAVA_HOME=C:\Program Files\Eclipse Adoptium\jdk-17.0.18.8-hotspot"
set "PATH=%JAVA_HOME%\bin;%PATH%"
echo Starting Neo4j with JAVA_HOME=%JAVA_HOME%
".\neo4j_server\neo4j\bin\neo4j.bat" console
