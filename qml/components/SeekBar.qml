import QtQuick
import "../theme.js" as Theme

Item {
    id: root
    property real value: 0
    property bool interactive: true
    property bool dragging: false
    property real dragRatio: 0
    property color fillColor: Theme.cobaltBright
    property color trackColor: Qt.rgba(1, 1, 1, 0.24)
    property color knobColor: Theme.cream
    signal seek(real ratio)

    implicitHeight: 24
    height: 24

    readonly property real shown: dragging ? dragRatio : Math.max(0, Math.min(1, value))
    readonly property real pad: 6

    function ratioAt(xpos) {
        return Math.max(0, Math.min(1, (xpos - pad) / Math.max(1, width - pad * 2)))
    }

    Rectangle {
        id: track
        anchors.verticalCenter: parent.verticalCenter
        x: root.pad
        width: Math.max(1, root.width - root.pad * 2)
        height: 3
        radius: 1.5
        color: root.trackColor
    }

    Rectangle {
        anchors.verticalCenter: track.verticalCenter
        x: track.x
        width: track.width * root.shown
        height: track.height
        radius: track.radius
        color: root.fillColor
        visible: width > 0.5
    }

    Rectangle {
        id: knob
        visible: root.interactive && (root.dragging || hoverArea.containsMouse) && root.enabled
        width: 12
        height: 12
        radius: 6
        color: root.knobColor
        border.color: Qt.rgba(0, 0, 0, 0.25)
        border.width: 1
        anchors.verticalCenter: parent.verticalCenter
        x: Math.max(0, Math.min(root.width - width, root.pad + root.shown * (root.width - root.pad * 2) - width / 2))
    }

    MouseArea {
        id: hoverArea
        anchors.fill: parent
        anchors.leftMargin: -root.pad
        anchors.rightMargin: -root.pad
        enabled: root.interactive && root.enabled
        hoverEnabled: true
        preventStealing: true
        cursorShape: root.interactive && root.enabled ? Qt.PointingHandCursor : Qt.ArrowCursor

        onPressed: (mouse) => {
            root.dragging = true
            root.dragRatio = root.ratioAt(mouse.x + root.pad)
            root.seek(root.dragRatio)
        }
        onPositionChanged: (mouse) => {
            if (!root.dragging) return
            root.dragRatio = root.ratioAt(mouse.x + root.pad)
            root.seek(root.dragRatio)
        }
        onReleased: (mouse) => {
            if (!root.dragging) return
            root.dragRatio = root.ratioAt(mouse.x + root.pad)
            root.seek(root.dragRatio)
            root.dragging = false
        }
        onCanceled: root.dragging = false
    }
}
