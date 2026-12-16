// SPDX-License-Identifier: LGPL-2.1-or-later

#include <QApplication>
#include <QDialog>
#include <QLineEdit>
#include <QSignalSpy>
#include <QTest>
#include <QTimer>

#include <Inventor/SoDB.h>

#include <App/ColorModel.h>
#include <Base/Observer.h>
#include <Gui/Dialogs/DlgSettingsColorGradientImp.h>
#include <Gui/SoFCColorBar.h>
#include <Gui/SoFCDB.h>

#include "src/App/InitApplication.h"

namespace
{
class CountingColorBarObserver final: public Base::Observer<int>
{
public:
    void OnChange(Base::Subject<int>&, int) override
    {
        ++notifications;
    }

    int notifications {0};
};
}  // namespace

class testDlgSettingsColorGradient: public QObject
{
    Q_OBJECT

public:
    testDlgSettingsColorGradient()
    {
        tests::initApplication();
        SoDB::init();
        if (!Gui::SoFCDB::isInitialized()) {
            Gui::SoFCDB::init();
        }
    }

private Q_SLOTS:
    void testSetNumberOfDecimalsDoesNotEmitSignal()
    {
        App::ColorGradient gradient;
        Gui::Dialog::DlgSettingsColorGradientImp dialog(gradient);
        QSignalSpy spy(&dialog, &Gui::Dialog::DlgSettingsColorGradientImp::colorModelChanged);

        // Changing precision from UI default (2) to ColorScaleOverlay default (3)
        // must not fire colorModelChanged before the user interacts with the dialog.
        dialog.setNumberOfDecimals(3, 385.38F, 2203.51F);

        QCOMPARE(spy.count(), 0);
        QCOMPARE(dialog.numberOfDecimals(), 3);
    }

    void testCustomizeCancelWithoutEditsDoesNotNotify()
    {
        auto* bar = new Gui::SoFCColorBar;
        bar->ref();
        bar->setRange(385.38F, 2203.51F, 3);

        CountingColorBarObserver observer;
        bar->Attach(&observer);

        QTimer::singleShot(0, [] {
            if (auto* dlg = qobject_cast<QDialog*>(QApplication::activeModalWidget())) {
                dlg->reject();
            }
        });
        bar->customize();

        QCOMPARE(observer.notifications, 0);
        QCOMPARE(bar->getMinValue(), 385.38F);
        QCOMPARE(bar->getMaxValue(), 2203.51F);

        bar->Detach(&observer);
        bar->unref();
    }

    void testCustomizeCancelAfterEditRestoresOriginalRange()
    {
        auto* bar = new Gui::SoFCColorBar;
        bar->ref();
        bar->setRange(385.38F, 2203.51F, 3);

        CountingColorBarObserver observer;
        bar->Attach(&observer);

        QTimer::singleShot(0, [] {
            if (auto* dlg = qobject_cast<Gui::Dialog::DlgSettingsColorGradientImp*>(
                    QApplication::activeModalWidget()
                )) {
                auto* minEdit = dlg->findChild<QLineEdit*>(QStringLiteral("floatLineEditMin"));
                QVERIFY(minEdit != nullptr);
                minEdit->selectAll();
                QTest::keyClicks(minEdit, QStringLiteral("500"));
                QTest::keyClick(minEdit, Qt::Key_Return);
                dlg->reject();
            }
        });
        bar->customize();

        QVERIFY(observer.notifications >= 2);
        QCOMPARE(bar->getMinValue(), 385.38F);
        QCOMPARE(bar->getMaxValue(), 2203.51F);

        bar->Detach(&observer);
        bar->unref();
    }
};

QTEST_MAIN(testDlgSettingsColorGradient)

#include "DlgSettingsColorGradient.moc"
