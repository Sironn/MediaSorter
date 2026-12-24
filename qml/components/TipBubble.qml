import QtQuick
import QtQuick.Controls
import QtQuick.Window
import "../theme.js" as Theme

Popup {
    id: root

    property string tipText: ""
    property string tipKey: ""
    property bool below: false
    property Item owner: null

    focus: false
    modal: false
    closePolicy: Popup.NoAutoClose
    padding: 0
    topPadding: 5
    bottomPadding: 5
    leftPadding: 10
    rightPadding: 10

    background: Rectangle {
        color: "#151D20"
        radius: 6
        border.width: 1
        border.color: Qt.rgba(1, 1, 1, 0.14)
    }

    contentItem: Row {
        id: row
        spacing: 8

        Text {
            text: root.tipText
            color: Theme.cream
            font.pixelSize: 12
            font.weight: Font.Medium
            anchors.verticalCenter: parent.verticalCenter
        }

        Rectangle {
            visible: root.tipKey !== ""
            width: keyText.implicitWidth + 13
            height: 20
            radius: 4
            color: Qt.rgba(1, 1, 1, 0.12)
            border.width: 1
            border.color: Qt.rgba(1, 1, 1, 0.18)
            anchors.verticalCenter: parent.verticalCenter

            Text {
                id: keyText
                anchors.centerIn: parent
                text: root.tipKey
                color: "#DFE7FF"
                font.family: backend.monoFamily
                font.pixelSize: 10
                font.weight: Font.DemiBold
                font.letterSpacing: 0.3
            }
        }
    }

    function showFor(item, text, key, belowIt) {
        owner = item
        tipText = text
        tipKey = key || ""
        below = !!belowIt
        open()
        Qt.callLater(place)
    }

    function place() {
        if (!owner) return
        var w = width > 0 ? width : implicitWidth
        var h = height > 0 ? height : implicitHeight
        var localX = Math.round((owner.width - w) / 2)
        var globalX = owner.mapToItem(null, localX, 0).x
        var win = owner ? owner.Window.window : null
        if (win) {
            var clamped = Math.max(8, Math.min(globalX, win.width - w - 8))
            localX += Math.round(clamped - globalX)
        }
        x = localX
        y = below ? owner.height + 8 : -h - 8
    }
}
