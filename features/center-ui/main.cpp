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
#include <QShortcut>
#include <QKeySequence>
#include <QDir>
#include <QFont>
#include <QPalette>
#include <QSpacerItem>
#include <QStyle>
#include <QResizeEvent>
#include <QHash>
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
    {"backup","Armazenamento","Backup","Cópias criptografadas, restauração e integridade","document-save"},
    {"processes","Desempenho","Monitor do sistema","Processos, CPU e memória","utilities-system-monitor"},
    {"memory","Desempenho","Memória e swap","Uso de memória — consulta","memory"},
    {"printers","Dispositivos","Impressoras","Impressoras e filas — consulta","printer"},
    {"hardware","Dispositivos","Hardware","Informações de hardware e drivers","computer"},
    {"updates","Segurança","Atualizações","Estado das atualizações atômicas — consulta","system-software-update"},
    {"security","Segurança","Diagnóstico de segurança","Proteções do sistema","security-high"},
    {"av","Segurança","Antivírus complementar","Consultar disponibilidade e opções do scanner","security-high"},
    {"vm","Compatibilidade","Máquinas virtuais","Gerenciar VMs na sessão do usuário","computer"},
    {"apps","Compatibilidade","Windows e jogos","Aplicativos opcionais, Wine e Proton","applications-games"},
    {"layout","Aparência","Layout Lumen","Aplicar layout após confirmação","preferences-desktop-theme"},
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
static QString actionKind(const QString &id) {
    static const QSet<QString> reports={"network","datetime","users","printers","storage",
        "memory","failed","services","updates","security"};
    if(reports.contains(id)) return "Consulta";
    if(id=="disks" || id=="layout") return "Exige confirmação";
    return "Ferramenta";
}
static QString keywords(const QString &id) {
    static const QHash<QString,QString> aliases={
        {"memory","ram uso consumo paginação"},
        {"processes","cpu desempenho tarefas"},
        {"network","internet wifi ethernet conexão"},
        {"datetime","relógio fuso horário ntp"},
        {"storage","ssd nvme hd espaço partição"},
        {"disks","ssd nvme hd particionar"},
        {"hardware","drivers gpu vídeo processador"},
        {"security","selinux secure boot firewall proteção"},
        {"updates","bootc atualização rollback"},
        {"av","clamav vírus scanner"},
        {"apps","wine proton exe windows"},
        {"vm","virtualização qemu kvm"},
        {"layout","super barra tarefas fusion signature"},
        {"appearance","wallpaper fundo desktop papel parede"}
    };
    return aliases.value(id);
}
static bool matches(const Entry &e,const QString &category,const QString &query) {
    if(category!=groups.first() && e.group!=category) return false;
    const QString text=folded(e.title+" "+e.description+" "+e.group+" "+keywords(e.id));
    for(const auto &term:folded(query).split(' ',Qt::SkipEmptyParts))
        if(!text.contains(term)) return false;
    return true;
}
class Center : public QWidget {
    QListWidget *side;
    QLineEdit *search;
    QLabel *count;
    QLabel *sectionTitle;
    QGridLayout *cards=nullptr;
    int columns=2;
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
        side=new QListWidget; side->setObjectName("lumenNavigation");
        const QStringList groupIcons={"view-grid","preferences-system","network-wired","drive-harddisk","utilities-system-monitor","printer","security-high","applications-games","preferences-desktop-theme","dialog-information"};
        for(int i=0;i<groups.size();++i) new QListWidgetItem(QIcon::fromTheme(groupIcons.at(i)),groups.at(i),side);
        side->setMinimumWidth(170); side->setMaximumWidth(220); side->setSpacing(2);
        side->setIconSize(QSize(20,20)); side->setAccessibleName("Categorias de administração");
        side->setCurrentRow(0); body->addWidget(side);
        auto *main=new QVBoxLayout; body->addLayout(main,1);
        search=new QLineEdit; search->setPlaceholderText("Pesquisar em todas as ferramentas… (Ctrl+F)"); search->setClearButtonEnabled(true);
        search->setAccessibleName("Pesquisar todas as ferramentas");
        search->setAccessibleDescription("Pesquisa global por nomes, categorias e termos como RAM, Wi-Fi e Wine.");
        main->addWidget(search);
        sectionTitle=new QLabel; QFont sectionFont=sectionTitle->font(); sectionFont.setPointSize(16); sectionFont.setBold(true); sectionTitle->setFont(sectionFont);
        main->addWidget(sectionTitle);
        count=new QLabel; count->setAccessibleName("Quantidade de ferramentas encontradas"); main->addWidget(count);
        auto *findShortcut=new QShortcut(QKeySequence::Find,this);
        connect(findShortcut,&QShortcut::activated,this,[this]{search->setFocus();search->selectAll();});
        auto *clearShortcut=new QShortcut(QKeySequence(Qt::Key_Escape),search);
        clearShortcut->setContext(Qt::WidgetShortcut);
        connect(clearShortcut,&QShortcut::activated,search,&QLineEdit::clear);
        // Scope styling to this window and use the current system palette, not
        // hard-coded colors. Keep native buttons and keyboard focus indications.
        setStyleSheet("QListWidget#lumenNavigation { border: 1px solid palette(mid); border-radius: 8px; padding: 5px; }"
                      "QListWidget#lumenNavigation::item { padding: 8px 5px; }"
                      "QFrame#lumenToolCard { background: palette(base); border: 1px solid palette(mid); border-radius: 8px; }"
                      "QLineEdit { padding: 6px; }");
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
    int gridColumns() const { return columns; }
protected:
    void resizeEvent(QResizeEvent *event) override {
        QWidget::resizeEvent(event);
        const int wanted=event->size().width()<850?1:2;
        if(cards && wanted!=columns) refresh();
    }
public:
    void choose(int row,const QString &query) { side->setCurrentRow(row); search->setText(query); refresh(); }
    void refresh() {
        columns=width()<850?1:2;
        cards->setColumnStretch(0,1);
        cards->setColumnStretch(1,columns==2?1:0);
        while(auto *item=cards->takeAt(0)) { delete item->widget(); delete item; }
        visibleActions.clear();
        const auto *selected=side->currentItem();
        const QString group=selected?selected->text():groups.first();
        const bool searching=!search->text().trimmed().isEmpty();
        sectionTitle->setText(searching?"Resultados da pesquisa":group);
        int matchCount=0;
        for(const auto &e:entries) if(matches(e,searching?groups.first():group,search->text())) ++matchCount;
        for(const auto &e:entries) {
            if(!matches(e,searching?groups.first():group,search->text())) continue;
            const int index=visibleActions.size(); visibleActions<<e.id;
            auto *card=new QFrame; card->setObjectName("lumenToolCard"); card->setFrameShape(QFrame::StyledPanel);
            auto *layout=new QVBoxLayout(card); layout->setSpacing(8); layout->setContentsMargins(12,12,12,12);
            auto *header=new QHBoxLayout;
            auto *symbol=new QLabel; const auto icon=QIcon::fromTheme(e.icon);
            if(!icon.isNull()){symbol->setPixmap(icon.pixmap(26,26));header->addWidget(symbol);}else delete symbol;
            auto *title=new QLabel(e.title); QFont f=title->font(); f.setBold(true); title->setFont(f); title->setWordWrap(true);
            header->addWidget(title,1); layout->addLayout(header);
            auto *description=new QLabel(e.description); description->setWordWrap(true); layout->addWidget(description,1);
            const QString kind=actionKind(e.id);
            auto *category=new QLabel(searching?e.group+" · "+kind:kind);
            category->setWordWrap(true);
            category->setAccessibleName(kind);
            layout->addWidget(category);
            auto *open=new QPushButton(kind=="Consulta"?"Consultar":"Abrir");
            open->setAccessibleName("Abrir "+e.title); open->setProperty("lumenAction",e.id);
            layout->addWidget(open,0,Qt::AlignLeft);
            connect(open,&QPushButton::clicked,this,[this,id=e.id]{
                if(testMode) { lastTestAction=id; return; }
                const QString backend="/usr/bin/lumen-center";
                if(!QFileInfo(backend).isExecutable() || !QProcess::startDetached(backend,{"--action",id}))
                    QMessageBox::warning(this,"Lumen Center","Ferramenta indisponível.");
            });
            card->setSizePolicy(QSizePolicy::Preferred,QSizePolicy::Maximum);
            cards->addWidget(card,index/columns,index%columns,1,matchCount==1?columns:1,Qt::AlignTop);
        }
        count->setText(QString::number(visibleActions.size())+(visibleActions.size()==1?" ferramenta":" ferramentas"));
        if(visibleActions.isEmpty()) {
            auto *empty=new QLabel("Nenhuma ferramenta encontrada. Tente outro nome ou termo de pesquisa.");
            empty->setWordWrap(true);
            cards->addWidget(empty,0,0,1,columns);
        }
        // The remaining viewport height belongs to a spacer, not to tool cards.
        cards->addItem(new QSpacerItem(0,0,QSizePolicy::Minimum,QSizePolicy::Expanding),
                       qMax(1,(int(visibleActions.size())+columns-1)/columns),0,1,columns);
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
        if(actionKind("memory")!="Consulta" || actionKind("disks")!="Exige confirmação" ||
           actionKind("settings")!="Ferramenta") return 1;
        window.choose(0,"ram swap"); if(window.visibleActions!=QStringList{"memory"}) return 1;
        window.choose(0,"wine proton"); if(window.visibleActions!=QStringList{"apps"}) return 1;
        window.choose(0,"selinux firewall"); if(window.visibleActions!=QStringList{"security"}) return 1;
        window.resize(680,450); window.choose(0,"");
        if(window.gridColumns()!=1 || window.visibleActions.size()!=23) return 1;
        window.resize(1000,660); window.choose(0,"");
        if(window.gridColumns()!=2 || window.visibleActions.size()!=23) return 1;
        qInfo("LUMEN_CENTER_RESPONSIVE_SEARCH=pass");
        window.choose(7,""); if(window.visibleActions.size()!=2) return 1;
        window.choose(0,"memoria swap"); if(window.visibleActions!=QStringList{"memory"}) return 1;
        bool clicked=false;
        for(auto *button:window.findChildren<QPushButton*>()) if(button->property("lumenAction").toString()=="memory") {button->click(); clicked=true;}
        if(!clicked||window.lastTestAction!="memory") return 1;
        window.choose(0,"sem resultado xyz"); if(!window.visibleActions.isEmpty()) return 1;
        window.choose(8,"aurora"); if(window.visibleActions!=QStringList{"appearance"}) return 1;
        window.choose(2,"memoria swap"); if(window.visibleActions!=QStringList{"memory"}) return 1;
        window.choose(2,""); if(window.visibleActions!=QStringList{"network"}) return 1;
        window.choose(0,""); if(window.visibleActions.size()!=23) return 1;
        // Optional CI-only preview export. Never runs in normal app mode.
        const QString previewDir=qEnvironmentVariable("LUMEN_QA_PREVIEW_DIR");
        if(!previewDir.isEmpty() && !waylandTest && app.platformName()=="offscreen"){
            QDir dir(previewDir);
            if(!dir.exists()) return 1;
            window.show(); app.processEvents();
            if(!window.grab().save(dir.filePath("center-overview.png"))) return 1;
            window.choose(6,""); app.processEvents();
            if(!window.grab().save(dir.filePath("center-security.png"))) return 1;
            window.resize(680,450); window.choose(2,"memoria swap"); app.processEvents();
            if(window.gridColumns()!=1 || !window.grab().save(dir.filePath("center-search-compact.png"))) return 1;
            window.close(); window.resize(1000,660); window.choose(0,"");
            qInfo("LUMEN_CENTER_PREVIEWS=pass");
        }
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
            if(!previewDir.isEmpty()) {
                QDir dir(previewDir);
                if(!dir.exists() || !preview.save(dir.filePath("center-wayland.png"))) return 1;
                qInfo("LUMEN_CENTER_WAYLAND_PREVIEW=pass");
            }
            qInfo().noquote()<<"QA_CENTER_STYLE="+app.style()->objectName();
            qInfo().noquote()<<"QA_CENTER_ICON_THEME="+QIcon::themeName();
            qInfo("LUMEN_CENTER_WAYLAND_WINDOW=pass");
            window.close();
        }
        return 0;
    }
    window.show();
    return app.exec();
}
