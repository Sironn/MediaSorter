import QtQuick
import QtQuick.Controls
import "../theme.js" as Theme

Popup {
    id: root
    property var slotData: ({})
    property int slotIndex: 0
    signal bindRequested(int index)
    signal shortcutRequested(int index)
    signal clearRequested(int index)
    signal removeRequested(int index)

    width: 192
    padding: 6
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
    background: Rectangle {
        color: Theme.surfaceHigh
        radius: 8
        border.width: 1
        border.color: Theme.lineStrong
    }
    contentItem: Column {
        spacing: 2
        Rectangle {
            width: parent.width
            height: 30
            radius: 4
            color: Theme.paper
            Row {
                x: 9
                anchors.verticalCenter: parent.verticalCenter
                spacing: 8
                Text {
                    text: "快捷键"
                    color: Theme.inkFaint
                    font.pixelSize: 11
                    anchors.verticalCenter: parent.verticalCenter
                }
                Rectangle {
                    width: Math.max(26, keyLabel.implicitWidth + 16)
                    height: 22
                    radius: 4
                    color: Theme.surfaceHigh
                    border.width: 1
                    border.color: Theme.lineStrong
                    anchors.verticalCenter: parent.verticalCenter
                    Text {
                        id: keyLabel
                        anchors.centerIn: parent
                        anchors.verticalCenterOffset: 1   // optical centering: key glyphs have no descenders
                        text: root.slotData.shortcut || root.slotData.key || ("" + (root.slotIndex + 1))
                        color: Theme.inkSoft
                        font.family: backend.monoFamily
                        font.pixelSize: 11
                        font.weight: Font.Normal
                        font.letterSpacing: 0.4
                    }
                }
            }
        }
        Rectangle {
            width: parent.width
            height: 1
            color: Theme.line
        }
        Repeater {
            model: [
                { "label": "更改文件夹…", "icon": "folder", "action": "bind", "danger": false },
                { "label": "设置快捷键…", "icon": "keyboard", "action": "shortcut", "danger": false },
                { "label": "清除绑定", "icon": "close", "action": "clear", "danger": false },
                { "label": "移除此按钮", "icon": "trash", "action": "remove", "danger": true }
            ]
            Rectangle {
                id: row
                readonly property bool rowEnabled: !(modelData.action === "clear" && !root.slotData.bound)
                readonly property bool active: rowEnabled && actionArea.containsMouse
                width: parent.width
                height: 32
                radius: 4
                color: active ? (modelData.danger ? Theme.dangerSoft : Theme.paper) : "transparent"
                opacity: rowEnabled ? 1 : 0.35
                Row {
                    x: 9
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 8
                    Icon {
                        name: modelData.icon
                        size: 14
                        color: modelData.danger ? Theme.danger : Theme.inkSoft
                        anchors.verticalCenter: parent.verticalCenter
                    }
                    Text {
                        text: index === 0
                              ? (root.slotData.bound ? "更改文件夹…" : "绑定文件夹…")
                              : modelData.label
                        color: modelData.danger ? Theme.danger : Theme.ink
                        font.pixelSize: 12
                        anchors.verticalCenter: parent.verticalCenter
                    }
                }
                MouseArea {
                    id: actionArea
                    anchors.fill: parent
                    hoverEnabled: true
                    enabled: row.rowEnabled
                    cursorShape: Qt.PointingHandCursor
                    onClicked: {
                        root.close()
                        if (modelData.action === "bind") root.bindRequested(root.slotIndex)
                        else if (modelData.action === "shortcut") root.shortcutRequested(root.slotIndex)
                        else if (modelData.action === "clear") root.clearRequested(root.slotIndex)
                        else root.removeRequested(root.slotIndex)
                    }
                }
            }
        }
    }
}
