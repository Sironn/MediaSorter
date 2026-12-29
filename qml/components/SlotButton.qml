import QtQuick
import QtQuick.Controls
import QtQuick.Window
import "../theme.js" as Theme

Item {
    id: root
    property var slotData: ({})
    property int slotIndex: 0
    readonly property bool bound: !!slotData.bound
    readonly property bool available: !!slotData.available
    readonly property color accent: Theme.slotColor(slotData.color || "cobalt")
    property bool hovered: false
    property bool dropReady: false
    property bool dropHovered: false
    property bool removing: false
    transformOrigin: Item.Center

    signal moveRequested(int index)
    signal bindRequested(int index)
    signal shortcutRequested(int index)
    signal clearRequested(int index)
    signal removeRequested(int index)

    width: 166
    height: 48

    function openMenu() {
        var gx = root.mapToItem(null, 0, 0).x
        var win = Window.window
        var target = gx
        if (win) target = Math.max(8, Math.min(gx, win.width - menu.width - 8))
        menu.x = Math.round(target - gx)
        menu.open()
    }

    function tipLabel() {
        if (!root.bound) return "绑定文件夹"
        if (!root.available) return "文件夹不可用 · 重新绑定"
        return "移入「" + (root.slotData.name || "") + "」"
    }

    onHoveredChanged: {
        if (hovered && !root.removing) tipTimer.restart()
        else {
            tipTimer.stop()
            tipBubble.close()
        }
    }

    onRemovingChanged: {
        tipTimer.stop()
        tipBubble.close()
        if (root.removing) {
            if (menu.opened) menu.close()
            shakePhaseTimer.restart()
        } else {
            shakePhaseTimer.stop()
            shakeAnim.stop()
            root.rotation = 0
        }
    }

    Timer {
        id: shakePhaseTimer
        interval: 43 * (root.slotIndex % 5)
        repeat: false
        onTriggered: {
            if (root.removing) {
                root.rotation = 1.5
                shakeAnim.start()
            }
        }
    }

    SequentialAnimation {
        id: shakeAnim
        loops: Animation.Infinite
        NumberAnimation { target: root; property: "rotation"; from: 1.6; to: -1.6; duration: 170; easing.type: Easing.InOutSine }
        NumberAnimation { target: root; property: "rotation"; from: -1.6; to: 1.6; duration: 170; easing.type: Easing.InOutSine }
    }

    Rectangle {
        anchors.fill: parent
        radius: 6
        color: root.bound && !root.available ? Theme.dangerSoft : Theme.surfaceHigh
        border.width: 1
        border.color: {
            if (!root.enabled) return Theme.line
            if (root.hovered) return root.bound && root.available ? root.accent : Theme.inkFaint
            if (!root.bound) return Theme.lineStrong
            return root.available ? Theme.line : "#D9A797"
        }
        Behavior on color { ColorAnimation { duration: 110 } }
        Behavior on border.color { ColorAnimation { duration: 110 } }
    }

    Rectangle {
        x: 10
        y: 11
        width: 26
        height: 26
        radius: 5
        color: root.bound ? root.accent : "transparent"
        border.width: root.bound ? 0 : 1
        border.color: Theme.lineStrong
        Text {
            anchors.centerIn: parent
            text: root.slotData.key || "1"
            color: root.bound ? Theme.cream : Theme.inkFaint
            font.family: backend.monoFamily
            font.pixelSize: 11
            font.weight: Font.DemiBold
        }
    }

    Column {
        x: 45
        y: 8
        width: root.width - 45 - 30
        spacing: 2
        Text {
            width: parent.width
            text: root.bound ? root.slotData.name : "绑定文件夹"
            color: root.bound ? Theme.ink : Theme.inkSoft
            font.pixelSize: 12
            font.weight: Font.DemiBold
            elide: Text.ElideMiddle
        }
        Text {
            width: parent.width
            text: !root.bound
                  ? "点击选择目标文件夹"
                  : (!root.available ? "文件夹不可用 · 点击重绑" : "点击移入这个文件夹")
            color: root.bound && !root.available ? Theme.danger : Theme.inkFaint
            font.pixelSize: 10
            elide: Text.ElideRight
        }
    }

    MouseArea {
        anchors.fill: parent
        anchors.rightMargin: 28
        enabled: !root.removing
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        cursorShape: Qt.PointingHandCursor
        onEntered: root.hovered = true
        onExited: root.hovered = false
        onPressed: (mouse) => {
            if (mouse.button === Qt.RightButton) {
                tipTimer.stop()
                tipBubble.close()
                root.openMenu()
            }
        }
        onClicked: (mouse) => {
            if (mouse.button !== Qt.LeftButton) return
            if (!root.bound || !root.available) root.bindRequested(root.slotIndex)
            else root.moveRequested(root.slotIndex)
        }
    }

    Item {
        objectName: "slotMoreButton"
        visible: !root.removing
        anchors.right: parent.right
        anchors.top: parent.top
        width: 28
        height: root.height
        z: 3

        Rectangle {
            id: moreWash
            anchors.right: parent.right
            anchors.rightMargin: 6
            anchors.verticalCenter: parent.verticalCenter
            width: 20
            height: 20
            radius: 5
            color: (moreArea.containsMouse || menu.opened)
                   ? Qt.rgba(0.07, 0.09, 0.1, 0.07) : Qt.rgba(0.07, 0.09, 0.1, 0)
            Behavior on color { ColorAnimation { duration: 110 } }

            Icon {
                anchors.centerIn: parent
                name: "dots"
                size: 15
                color: (moreArea.containsMouse || menu.opened) ? Theme.ink : Theme.inkFaint
            }
        }

        MouseArea {
            id: moreArea
            anchors.fill: parent
            hoverEnabled: true
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            cursorShape: Qt.PointingHandCursor
            onClicked: (mouse) => {
                if (mouse.button === Qt.RightButton) root.openMenu()
                else {
                    tipTimer.stop()
                    tipBubble.close()
                    root.openMenu()
                }
            }
        }
    }

    Timer {
        id: tipTimer
        interval: 420
        repeat: false
        onTriggered: {
            if (root.hovered && !root.removing && !menu.opened) {
                tipBubble.showFor(root, root.tipLabel(), root.slotData.shortcut || root.slotData.key || "", false)
            }
        }
    }

    // Swallows body/right-clicks while in remove mode; only the badge deletes.
    MouseArea {
        anchors.fill: parent
        visible: root.removing
        enabled: root.removing
        z: 15
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        cursorShape: Qt.ArrowCursor
        onPressed: (mouse) => { mouse.accepted = true }
        onClicked: (mouse) => { mouse.accepted = true }
    }

    Rectangle {
        id: removeBadge
        objectName: "slotRemoveBadge"
        x: root.width - width - 4
        y: 4
        width: 20
        height: 20
        radius: 5
        z: 20
        visible: root.removing
        rotation: -root.rotation
        color: badgeArea.containsMouse ? Theme.dangerSoft : Theme.surfaceHigh
        border.width: 1
        border.color: badgeArea.containsMouse ? Theme.danger : Theme.lineStrong

        Behavior on color { ColorAnimation { duration: 110 } }
        Behavior on border.color { ColorAnimation { duration: 110 } }

        Rectangle {
            anchors.centerIn: parent
            width: 10
            height: 2
            radius: 1
            color: badgeArea.containsMouse ? Theme.danger : Theme.ink
            Behavior on color { ColorAnimation { duration: 110 } }
        }

        MouseArea {
            id: badgeArea
            anchors.fill: parent
            anchors.margins: -3
            hoverEnabled: true
            acceptedButtons: Qt.LeftButton
            cursorShape: Qt.PointingHandCursor
            onClicked: (mouse) => {
                mouse.accepted = true
                tipBubble.close()
                root.removeRequested(root.slotIndex)
            }
        }
    }

    Rectangle {
        anchors.fill: parent
        radius: 6
        color: root.dropHovered ? Qt.rgba(0.145, 0.31, 0.847, 0.12) : "transparent"
        border.width: root.dropReady ? (root.dropHovered ? 2 : 1) : 0
        border.color: root.dropHovered ? Theme.cobalt : Theme.cobaltWash
        visible: root.dropReady
        z: 10
        Behavior on color { ColorAnimation { duration: 110 } }
    }

    TipBubble {
        id: tipBubble
        owner: root
    }

    SlotMenu {
        id: menu
        objectName: "slotMenu"
        y: -height - 4
        slotData: root.slotData
        slotIndex: root.slotIndex
        onOpened: tipBubble.close()
        onBindRequested: (index) => root.bindRequested(index)
        onShortcutRequested: (index) => root.shortcutRequested(index)
        onClearRequested: (index) => root.clearRequested(index)
        onRemoveRequested: (index) => root.removeRequested(index)
    }
}
