#!/usr/bin/env bash

export DISPLAY=:99
export JMETER_HOME=/opt/apache-jmeter-5.6.3
export PATH="$JMETER_HOME/bin:$PATH"
echo "DISPLAY": $DISPLAY
echo "JMETER_HOME": $JMETER_HOME
echo "PATH": $PATH
exec "$JMETER_HOME/bin/jmeter"