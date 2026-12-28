import QtQuick
import "../theme.js" as Theme

Item {
    id: root
    property string kind: "info"
    property string message: ""
    property bool shown: false
    property int duration: 2600

    width: Math.min(540, row.implicitWidth + 30)
    height: 40
    opacity: shown ? 1 : 0
    visible: opacity > 0.01

    function show(k, msg) {
        kind = k || "info"
        message = msg || ""
        shown = true
        hideTimer.restart()
    }

    Behavior on opacity { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }

    Rectangle {
        anchors.fill: parent
        radius: 6
        color: "#1A2225"
        border.width: 1
        border.color: Qt.rgba(1, 1, 1, 0.1)
    }

    Row {
        id: row
        x: 15
        anchors.verticalCenter: parent.verticalCenter
        spacing: 9

        Icon {
            anchors.verticalCenter: parent.verticalCenter
            name: root.kind === "error" ? "warning" : (root.kind === "success" ? "check" : "image")
            size: 15
            weight: 2
            color: root.kind === "error" ? "#F2A48C" : (root.kind === "success" ? "#90D4B7" : "#B9C9FF")
        }
        Text {
            anchors.verticalCenter: parent.verticalCenter
            width: Math.min(implicitWidth, 460)
            text: root.message
            color: Theme.cream
            font.pixelSize: 12
            elide: Text.ElideRight
        }
    }

    Timer {
        id: hideTimer
        interval: root.duration
        onTriggered: root.shown = false
    }
}
