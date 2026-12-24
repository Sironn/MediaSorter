import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme.js" as Theme

Popup {
    id: root

    property int slotIndex: -1
    property string slotName: ""
    property string currentDisplay: ""
    property string capturedSeq: ""
    property string capturedDisplay: ""
    property string conflict: ""
    property bool active: false
    property bool accepted: false

    signal confirmed(int index, string sequence)
    signal resetRequested(int index)
    signal cancelled()

    modal: true
    focus: true
    width: 440
    padding: 0
    closePolicy: Popup.CloseOnEscape
    x: Math.round((parent.width - width) / 2)
    y: Math.round((parent.height - height) / 2)

    function openFor(index, slot) {
        slotIndex = index
        slotName = slot && slot.bound ? slot.name : ""
        currentDisplay = slot ? (slot.shortcut || slot.key || "") : ""
        capturedSeq = ""
        capturedDisplay = ""
        conflict = ""
        accepted = false
        active = true
        open()
        Qt.callLater(captureArea.forceActiveFocus)
    }

    onOpened: captureArea.forceActiveFocus()
    onClosed: {
        active = false
        if (!accepted) root.cancelled()
    }

    Overlay.modal: Rectangle {
        color: Qt.rgba(0.03, 0.05, 0.06, 0.52)
    }

    background: Rectangle {
        color: Theme.surfaceHigh
        radius: 10
        border.width: 1
        border.color: Theme.lineStrong
    }

    contentItem: ColumnLayout {
        spacing: 0

        ColumnLayout {
            Layout.fillWidth: true
            Layout.margins: 26
            Layout.topMargin: 24
            Layout.bottomMargin: 14
            spacing: 8

            RowLayout {
                spacing: 10
                Rectangle {
                    width: 30
                    height: 30
                    radius: 6
                    color: Theme.cobaltSoft
                    Icon {
                        anchors.centerIn: parent
                        name: "keyboard"
                        size: 17
                        color: Theme.cobaltDeep
                    }
                }
                Text {
                    text: "设置快捷键"
                    color: Theme.ink
                    font.pixelSize: 19
                    font.weight: Font.DemiBold
                    Layout.fillWidth: true
                }
                Text {
                    text: "当前"
                    color: Theme.inkSoft
                    font.pixelSize: 10
                }
                Rectangle {
                    // Fixed-height chip with a floor width so narrow keys (1–9)
                    // keep generous, even side padding around the glyph.
                    height: 24
                    width: Math.max(28, currentLabel.implicitWidth + 16)
                    radius: 4
                    color: Theme.surfaceHigh
                    border.width: 1
                    border.color: Theme.lineStrong
                    Text {
                        id: currentLabel
                        anchors.centerIn: parent
                        anchors.verticalCenterOffset: 1   // optical centering: key glyphs have no descenders
                        text: root.currentDisplay
                        color: Theme.inkSoft
                        font.family: backend.monoFamily
                        font.pixelSize: 11
                        font.weight: Font.Normal
                        font.letterSpacing: 0.4
                    }
                }
            }

            Text {
                text: "按钮 " + (root.slotIndex + 1) + (root.slotName !== "" ? " · " + root.slotName : "")
                color: Theme.inkSoft
                font.pixelSize: 12
            }

            FocusScope {
                id: captureArea
                Layout.fillWidth: true
                Layout.topMargin: 4
                Layout.preferredHeight: 86
                focus: true

                Rectangle {
                    anchors.fill: parent
                    radius: 6
                    color: captureArea.activeFocus ? "#F6F8FE" : Theme.paper
                    border.width: captureArea.activeFocus ? 2 : 1
                    border.color: captureArea.activeFocus ? Theme.cobalt : Theme.line
                    Behavior on color { ColorAnimation { duration: 110 } }
                    Behavior on border.color { ColorAnimation { duration: 110 } }
                }

                Column {
                    anchors.centerIn: parent
                    spacing: 4

                    Text {
                        anchors.horizontalCenter: parent.horizontalCenter
                        visible: root.capturedSeq === ""
                        text: "请按下新快捷键…"
                        color: Theme.inkSoft
                        font.pixelSize: 14
                        font.weight: Font.Medium
                    }
                    Text {
                        anchors.horizontalCenter: parent.horizontalCenter
                        visible: root.capturedSeq !== ""
                        text: root.capturedDisplay
                        color: Theme.ink
                        font.family: backend.monoFamily
                        font.pixelSize: 22
                        font.weight: Font.DemiBold
                    }
                    Text {
                        anchors.horizontalCenter: parent.horizontalCenter
                        text: "支持单键或 ⌘/Ctrl、Alt、Shift 组合"
                        color: Theme.inkFaint
                        font.pixelSize: 10
                    }
                }

                MouseArea {
                    anchors.fill: parent
                    onClicked: captureArea.forceActiveFocus()
                }

                Keys.onPressed: (event) => {
                    if (event.key === Qt.Key_Escape) {
                        event.accepted = true
                        root.accepted = false
                        root.close()
                        return
                    }
                    if (event.isAutoRepeat) {
                        event.accepted = true
                        return
                    }
                    if (event.key === Qt.Key_Tab && event.modifiers === Qt.NoModifier) {
                        return
                    }
                    var modKeys = [
                        Qt.Key_Shift, Qt.Key_Control, Qt.Key_Meta, Qt.Key_Alt,
                        Qt.Key_AltGr, Qt.Key_CapsLock, Qt.Key_Super_L, Qt.Key_Super_R
                    ]
                    if (modKeys.indexOf(event.key) !== -1) {
                        event.accepted = true
                        return
                    }
                    var seq = backend.normalizeShortcut(event.key, event.modifiers)
                    event.accepted = true
                    captureArea.forceActiveFocus()
                    if (seq === "") {
                        root.conflict = "这个按键不能作为快捷键，请换一个"
                        return
                    }
                    root.capturedSeq = seq
                    root.capturedDisplay = backend.describeShortcut(seq)
                    root.conflict = backend.checkShortcutConflict(root.slotIndex, seq)
                }
            }

            Item {
                Layout.fillWidth: true
                Layout.preferredHeight: 34

                Row {
                    width: parent.width
                    y: 2
                    spacing: 7
                    visible: root.conflict !== ""

                    Icon {
                        name: "warning"
                        size: 15
                        color: Theme.danger
                        weight: 1.8
                        y: 1
                    }
                    Text {
                        width: parent.width - 22
                        text: root.conflict
                        color: Theme.dangerDeep
                        font.pixelSize: 12
                        lineHeight: 1.4
                        wrapMode: Text.Wrap
                        elide: Text.ElideRight
                        maximumLineCount: 2
                    }
                }

                Text {
                    visible: root.conflict === ""
                    y: 7
                    text: "Esc 取消 · 按下的按键会立即识别"
                    color: Theme.inkFaint
                    font.pixelSize: 11
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            height: 1
            color: Theme.line
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: 20
            Layout.rightMargin: 20
            Layout.topMargin: 12
            Layout.bottomMargin: 14
            spacing: 7

            AppButton {
                text: "恢复默认"
                iconName: "restart"
                variant: "ghost"
                iconSize: 14
                horizPad: 10
                implicitHeight: 34
                fontPx: 12
                tip: "恢复为一个当前空闲的默认数字键"
                onClicked: {
                    root.accepted = true
                    root.resetRequested(root.slotIndex)
                    root.close()
                }
            }

            Item { Layout.fillWidth: true }

            AppButton {
                text: "取消"
                variant: "secondary"
                horizPad: 15
                implicitHeight: 34
                fontPx: 12
                onClicked: {
                    root.accepted = false
                    root.close()
                }
            }
            AppButton {
                text: "保存"
                iconName: "check"
                variant: "primary"
                strong: true
                iconSize: 14
                horizPad: 15
                implicitHeight: 34
                fontPx: 12
                enabled: root.capturedSeq !== "" && root.conflict === ""
                onClicked: {
                    root.accepted = true
                    root.confirmed(root.slotIndex, root.capturedSeq)
                    root.close()
                }
            }
        }
    }
}
