import QtQuick
import "../theme.js" as Theme

Item {
    id: root
    property real size: 26
    width: size
    height: size

    Rectangle {
        anchors.fill: parent
        radius: root.size * 0.22
        color: Theme.ink
    }

    readonly property real gap: root.size * 0.075
    readonly property real pad: root.size * 0.2
    readonly property real cell: (root.size - pad * 2 - gap) / 2

    Repeater {
        model: [
            { "cx": 0, "cy": 0, "hot": true },
            { "cx": 1, "cy": 0, "hot": false },
            { "cx": 0, "cy": 1, "hot": false },
            { "cx": 1, "cy": 1, "hot": false }
        ]
        Rectangle {
            x: root.pad + modelData.cx * (root.cell + root.gap)
            y: root.pad + modelData.cy * (root.cell + root.gap)
            width: root.cell
            height: root.cell
            radius: root.size * 0.045
            color: modelData.hot ? Theme.cobaltBright : Theme.cream
        }
    }
}
