// Lumen Center native UI prototype. No privilege escalation, shell or background daemon.
#include <QApplication>
#include <QWidget>
#include <QLabel>
#include <QListWidget>
#include <QLineEdit>
#include <QScrollArea>
#include <QVBoxLayout>
#include <QHBoxLayout>
#include <QGridLayout>
#include <QPushButton>
#include <QProcess>
#include <QMessageBox>
#include <QIcon>
#include <QSet>
#include <QVector>
#include <QFrame>
#include <QSizePolicy>
#include <QFileInfo>
#include <QDebug>
#include <QWindow>
#include <QElapsedTimer>
#include <QThread>
#include <QPixmap>
#include <unistd.h>

struct Entry { QString id, group, title, description, icon; };
static const QVector<Entry> entries = {
    {"settings","Sistema","Configurações","Rede, usuários, dispositivos e sistema","preferences-system"},
    {"datetime","Sistema","Data e hora","Horário e sincronização — consulta","preferences-system-time"},
    {"users","Sistema","Usuários","Sessões de usuários — consulta","system-users"},
    {"power","Sistema","Energia e bateria","Perfis e configurações de energia","battery"},
    {"network","Rede","Conexões","Interfaces e conexões ativas — consulta","network-wired"},
    {"files","Armazenamento","Arquivos","Abrir o gerenciador de arquivos","system-file-manager"},
    {"storage","Armazenamento","Discos e volumes","Partições, capacidade e montagem — consulta","drive-harddisk"},
    {"disks","Armazenamento","Gerenciar partições","Alterações exigem confirmação; bloqueado no Live","partitionmanager"},
    {"backup","Armazenamento","Backup","Informações de backup e restauração","document-save"},
    {"processes","Desempenho","Monitor do sistema","Processos, CPU e memória","utilities-system-monitor"},
    {"memory","Desempenho","Memória e swap","Uso de memória — consulta","memory"},
    {"printers","Dispositivos","Impressoras","Impressoras e filas — consulta","printer"},
    {"hardware","Dispositivos","Hardware","Informações de hardware e drivers","computer"},
    {"updates","Segurança","Atualizações","Estado das atualizações atômicas — consulta","system-software-update"},
    {"security","Segurança","Diagnóstico de segurança","Proteções do sistema","security-high"},
    {"av","Segurança","Antivírus","Estado e assinaturas do ClamAV","security-high"},
    {"vm","Compatibilidade","Máquinas virtuais","Abrir ferramenta de virtualização","computer"},
    {"apps","Compatibilidade","Windows e jogos","Aplicativos opcionais, Wine e Proton","applications-games"},
    {"layout","Aparência","Lumen Signature","Aplicar layout após confirmação","preferences-desktop-theme"},
    {"appearance","Aparência","Lumen Aurora","Selecionar papel de parede","preferences-desktop-wallpaper"},
    {"logs","Diagnóstico","Logs","Consultar logs do sistema","text-x-log"},
    {"services","Diagnóstico","Serviços","Consultar unidades do sistema","system-run"},
    {"failed","Diagnóstico","Unidades com falha","Consultar falhas de serviços","dialog-warning"},
};
static const QStringList groups = {"Visão geral","Sistema","Rede","Armazenamento","Desempenho","Dispositivos","Segurança","Compatibilidade","Aparência","Diagnóstico"};
static QString folded(QString s) {
    s=s.normalized(QString::NormalizationForm_D);
    QString result;
    for (const QChar c:s) if (c.category()!=QChar::Mark_NonSpacing && c.category()!=QChar::Mark_SpacingCombining && c.category()!=QChar::Mark_Enclosing) result+=c;
    return result.toCaseFolded().simplified();
}
static bool matches(const Entry &e,const QString &category,const QString &query) {
    if(category!=groups.first() && e.group!=category) return false;
    const QString text=folded(e.title+" "+e.description+" "+e.group);
    for(const auto &term:folded(query).split(' ',Qt::SkipEmptyParts))
        if(!text.contains(term)) return false;
    return true;
}
class Center : public QWidget {
    QListWidget *side;
    QLineEdit *search;
    QLabel *count;
    QGridLayout *cards;
    bool testMode;
public:
    QStringList visibleActions;
    explicit Center(bool testing=false):testMode(testing) {
        setWindowTitle("Lumen Center");
        resize(1000,660); setMinimumSize(680,450);
        auto *outer=new QVBoxLayout(this);
        outer->setContentsMargins(20,20,20,16); outer->setSpacing(14);
        auto *heading=new QLabel("Lumen Center");
        QFont font=heading->font(); font.setPointSize(24); font.setBold(true); heading->setFont(font);
        outer->addWidget(heading);
        auto *sub=new QLabel("Administração do sistema  ·  Lumen Fusion");
        outer->addWidget(sub);
        auto *body=new QHBoxLayout; body->setSpacing(20); outer->addLayout(body,1);
        side=new QListWidget; side->addItems(groups); side->setMinimumWidth(170); side->setMaximumWidth(220);
        side->setCurrentRow(0); body->addWidget(side);
        auto *main=new QVBoxLayout; body->addLayout(main,1);
        search=new QLineEdit; search->setPlaceholderText("Pesquisar configurações e ferramentas…"); search->setClearButtonEnabled(true);
        search->setAccessibleName("Pesquisar ferramentas"); main->addWidget(search);
        count=new QLabel; main->addWidget(count);
        auto *scroll=new QScrollArea; scroll->setWidgetResizable(true); scroll->setFrameShape(QFrame::NoFrame);
        auto *content=new QWidget; cards=new QGridLayout(content); cards->setAlignment(Qt::AlignTop);
        cards->setContentsMargins(0,4,4,4); cards->setSpacing(10); cards->setColumnStretch(0,1); cards->setColumnStretch(1,1);
        scroll->setWidget(content); main->addWidget(scroll,1);
        auto *footer=new QLabel("As ferramentas nativas mantêm suas próprias confirmações e permissões.");
        footer->setWordWrap(true); outer->addWidget(footer);
        connect(side,&QListWidget::currentRowChanged,this,[this](int){refresh();});
        connect(search,&QLineEdit::textChanged,this,[this](const QString&){refresh();});
        refresh();
    }
    void choose(int row,const QString &query) { side->setCurrentRow(row); search->setText(query); refresh(); }
    void refresh() {
        while(auto *item=cards->takeAt(0)) { delete item->widget(); delete item; }
        visibleActions.clear();
        const auto *selected=side->currentItem();
        const QString group=selected?selected->text():groups.first();
        for(const auto &e:entries) {
            if(!matches(e,group,search->text())) continue;
            const int index=visibleActions.size(); visibleActions<<e.id;
            auto *card=new QFrame; card->setFrameShape(QFrame::StyledPanel);
            auto *layout=new QVBoxLayout(card); layout->setSpacing(6);
            auto *title=new QLabel(e.title); QFont f=title->font(); f.setBold(true); title->setFont(f); title->setWordWrap(true);
            layout->addWidget(title);
            auto *description=new QLabel(e.description); description->setWordWrap(true); layout->addWidget(description,1);
            auto *open=new QPushButton(QIcon::fromTheme(e.icon),"Abrir");
            open->setAccessibleName("Abrir "+e.title); open->setProperty("lumenAction",e.id);
            layout->addWidget(open,0,Qt::AlignLeft);
            connect(open,&QPushButton::clicked,this,[this,id=e.id]{
                if(testMode) { lastTestAction=id; return; }
                const QString backend="/usr/bin/lumen-center";
                if(!QFileInfo(backend).isExecutable() || !QProcess::startDetached(backend,{"--action",id}))
                    QMessageBox::warning(this,"Lumen Center","Ferramenta indisponível.");
            });
            cards->addWidget(card,index/2,index%2);
        }
        count->setText(QString::number(visibleActions.size())+" ferramentas");
        if(visibleActions.isEmpty()) cards->addWidget(new QLabel("Nenhuma ferramenta encontrada."),0,0,1,2);
    }
    QString lastTestAction;
};
int main(int argc,char **argv) {
    QApplication app(argc,argv);
    app.setApplicationName("Lumen Center");
    const bool waylandTest=app.arguments()==QStringList{app.arguments().first(),"--wayland-test"};
    const bool selfTest=waylandTest || app.arguments()==QStringList{app.arguments().first(),"--self-test"};
    if(waylandTest && (getuid()==0 || app.platformName()!="wayland")) return 2;
    if(!selfTest && (getuid()==0 || app.arguments().size()!=1)) return 2;
    Center window(selfTest);
    if(selfTest) {
        QSet<QString> ids;
        for(const auto &e:entries) { if(ids.contains(e.id)||!groups.contains(e.group)) return 1; ids.insert(e.id); }
        if(ids.size()!=23 || window.visibleActions.size()!=23) return 1;
        window.choose(7,""); if(window.visibleActions.size()!=2) return 1;
        window.choose(0,"memoria swap"); if(window.visibleActions!=QStringList{"memory"}) return 1;
        bool clicked=false;
        for(auto *button:window.findChildren<QPushButton*>()) if(button->property("lumenAction").toString()=="memory") {button->click(); clicked=true;}
        if(!clicked||window.lastTestAction!="memory") return 1;
        window.choose(0,"sem resultado xyz"); if(!window.visibleActions.isEmpty()) return 1;
        window.choose(8,"aurora"); if(window.visibleActions!=QStringList{"appearance"}) return 1;
        window.choose(0,""); if(window.visibleActions.size()!=23) return 1;
        qInfo("LUMEN_CENTER_NATIVE_UI=pass (23 actions, categories, search, safe click)");
        if(waylandTest) {
            window.show();
            QElapsedTimer timer; timer.start();
            while((!window.windowHandle() || !window.windowHandle()->isExposed()) && timer.elapsed()<12000) {
                app.processEvents();
                QThread::msleep(50);
            }
            if(!window.windowHandle() || !window.windowHandle()->isExposed()) return 1;
            app.processEvents();
            const auto preview=window.grab();
            if(preview.isNull() || preview.width()<680 || preview.height()<450) return 1;
            qInfo("LUMEN_CENTER_WAYLAND_WINDOW=pass");
            window.close();
        }
        return 0;
    }
    window.show();
    return app.exec();
}
