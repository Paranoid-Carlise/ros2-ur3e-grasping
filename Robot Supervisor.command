#!/bin/zsh

set -e

PROJECT="/Users/carl/Vscode/Robotic_arms"
UBUNTU="carl@192.168.64.4"
VMRUN="/Applications/VMware Fusion.app/Contents/Library/vmrun"
VMX="/Users/carl/Virtual Machines.localized/Ubuntu 64-bit Arm 24.04.3.vmwarevm/Ubuntu 64-bit Arm 24.04.3.vmx"

echo "Starting Ubuntu VM..."
"$VMRUN" start "$VMX" gui || true

echo "Waiting for Ubuntu..."
for attempt in {1..30}; do
    if ssh \
        -o BatchMode=yes \
        -o ConnectTimeout=2 \
        "$UBUNTU" "true" 2>/dev/null; then
        break
    fi

    if [[ "$attempt" == "30" ]]; then
        echo "Ubuntu did not become available."
        read
        exit 1
    fi

    sleep 2
done

echo "Starting ROS 2..."
ssh "$UBUNTU" "systemctl --user start ur3e-ros-live.service"

cd "$PROJECT"
exec ./.venv/bin/python deterministic_supervisor.py --live --batch
