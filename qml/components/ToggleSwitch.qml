import QtQuick
import "../theme.js" as Theme

Item {
    id: root
    objectName: "toggleSwitch"

    property bool checked: false
    property bool hovered: hoverArea.containsMouse

    signal toggled(bool checked)

    implicitWidth: 42
    implicitHeight: 24
    activeFocusOnTab: true

    function activate() {
        root.toggled(!root.checked)
    }

    Keys.onSpacePressed: root.activate()
    Keys.onReturnPressed: root.activate()
    Keys.onEnterPressed: root.activate()

    Rectangle {
        id: track
        anchors.fill: parent
        radius: height / 2
        color: root.checked
               ? (hoverArea.pressed ? Theme.cobaltDeep : (root.hovered ? "#1E45C4" : Theme.cobalt))
               : (root.hovered ? "#C3CDC4" : Theme.lineStrong)
        border.width: root.activeFocus ? 2 : 0
        border.color: root.activeFocus ? Theme.cobaltWash : "transparent"
        Behavior on color { ColorAnimation { duration: 120 } }
    }

    Rectangle {
        id: knob
        width: 18
        height: 18
        radius: 9
        y: 3
        x: root.checked ? root.width - width - 3 : 3
        color: Theme.surfaceHigh
        border.width: 1
        border.color: Qt.rgba(0.07, 0.09, 0.1, 0.12)
        Behavior on x { NumberAnimation { duration: 130; easing.type: Easing.OutCubic } }
    }

    MouseArea {
        id: hoverArea
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: root.activate()
    }

    Rectangle {
        anchors.fill: parent
        anchors.margins: -3
        radius: height / 2 + 3
        color: "transparent"
        border.width: 2
        border.color: Theme.cobalt
        visible: root.activeFocus
        z: 4
    }
}
