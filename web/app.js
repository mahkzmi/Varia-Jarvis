(() => {
  "use strict";
  const $ = (s, r=document) => r.querySelector(s);
  const $$ = (s, r=document) => [...r.querySelectorAll(s)];
  const store = sessionStorage;
  const SUPABASE_URL = "https://vnqcvabaygrtneclayzo.supabase.co";
  const SUPABASE_PUBLISHABLE_KEY = "sb_publishable_jC30HZB6rfeDi3-iQAhmpg_7PaX03Tz";
  const DEFAULT_API_BASE = "https://variajarvis-api.onrender.com";
  const state = {
    locale: store.getItem("vj_locale") || "fa",
    apiBase: DEFAULT_API_BASE,
    token: store.getItem("vj_token") || "",
    refreshToken: store.getItem("vj_refresh_token") || "",
    farms: [], activeFarmId: store.getItem("vj_farm_id") || "", activeFarm: null,
    observations: JSON.parse(store.getItem("vj_observations") || "[]"),
    irrigationEvents: [], irrigationPlans: [], historySummary: null, lastAssessment: null,
    connected: false, returnFocus: null
  };
  const fa = {
    skip:"رفتن به محتوای اصلی",brandTag:"همیار هوشمند آبیاری",workspace:"فضای کار مزرعه",
    navOverview:"نمای کلی",navFarm:"پروفایل مزرعه",navIrrigation:"برنامه آبیاری",navObservations:"مشاهدات خاک",navAssistant:"دستیار زراعی",navHistory:"سوابق و گزارش‌ها",
    needHelp:"راهنمای شروع",helpText:"اطلاعات مزرعه را کامل کنید.",workspacePlan:"نسخه آزمایشی",crumbProduct:"VariaJarvis",demoMode:"محیط نمایشی",
    overviewEyebrow:"مدیریت هوشمند آب",greeting:"سلام، مزرعه امروز چه وضعی دارد؟",overviewSub:"وضعیت آب، داده‌های خاک و تصمیم بعدی آبیاری را یک‌جا ببینید.",
    bamLocation:"بم، کرمان",demoNoticeTitle:"این یک پیش‌نمایش تعاملی است.",demoNoticeBody:"اعداد و مزرعه نمایش‌داده‌شده داده آزمایشی هستند؛ هیچ توصیه‌ای برای اجرای واقعی آبیاری محسوب نمی‌شوند.",connectApi:"اتصال به API",
    activeFarm:"مزرعه فعال · نمونه سناریو",farmTitle:"نخلستان مضافتی بم",farmDescription:"نخل بالغ بارده · آبیاری قطره‌ای · اقلیم گرم و خشک",cropTag:"خرمای مضافتی",irrigationTag:"قطره‌ای",climateTag:"گرم و خشک",
    todaySignals:"شاخص‌های امروز",todaySignalsSub:"خلاصه‌ای از وضعیت نمونه برای نمایش قابلیت‌ها",sampleData:"داده نمونه",
    et0Label:"تبخیر و تعرق مرجع",et0Foot:"ET₀ · نمونه محاسباتی",etcLabel:"نیاز آبی گیاه",etcFoot:"ETc · با Kc فرضی ۰٫۹",
    depletionLabel:"تخلیه آب ناحیه ریشه",depletionFoot:"در برابر آستانه RAW = ۶۰",decisionLabel:"وضعیت مدل آبیاری",decisionValue:"نیاز به بررسی آبیاری",decisionFoot:"عبور از آستانه تخلیه مجاز",
    decisionEyebrow:"تصمیم پیشنهادی مدل",decisionTitle:"زمان بررسی آبیاری فرا رسیده است",reviewRequired:"نیازمند بررسی",
    decisionIntro:"در سناریوی نمونه، تخلیه آب ناحیه ریشه از آستانه RAW عبور کرده است. پیش از اجرا، داده‌های خاک و سامانه قطره‌ای را بررسی کنید.",
    rootDepletion:"تخلیه فعلی",rawThreshold:"آستانه RAW",rootWater:"آب قابل استفاده کل (TAW)",availableWater:"ذخیره آب قابل استفاده",depleted:"تخلیه شده",fieldCapacity:"ظرفیت زراعی",rawMark:"آستانه RAW",wiltingPoint:"نقطه پژمردگی دائم",
    viewPlan:"بررسی برنامه آبیاری",addObservation:"ثبت مشاهده خاک",methodNote:"مدل فعلی، ناحیه ریشه را یکنواخت فرض می‌کند و الگوی خیس‌شدگی موضعی قطره‌ای را شبیه‌سازی نمی‌کند.",
    farmReadiness:"آمادگی داده مزرعه",completeProfile:"پروفایل مزرعه",profilePrompt:"برای دقیق‌تر شدن برآورد، این اطلاعات را تکمیل کنید.",
    locationKnown:"موقعیت جغرافیایی",cropKnown:"محصول و رقم",soilKnown:"ویژگی‌های پایه خاک",sensorKnown:"داده حسگر یا نمونه‌برداری",registered:"ثبت شده",notProvided:"ارائه نشده",completeFarm:"تکمیل مشخصات مزرعه",
    waterBalance:"تراز آب خاک",depletionTrend:"روند تخلیه رطوبتی",illustrative:"نمایشی",depletionSeries:"تخلیه نمونه",rawSeries:"آستانه RAW",rawAxis:"RAW ۶۰",
    chartDisclaimer:"این نمودار صرفاً برای نمایش رابط است و از حسگر یا ثبت روزانه دریافت نشده است.",
    nextSteps:"گام بعدی",improveDecision:"برای تصمیم مطمئن‌تر",stepOne:"رطوبت ناحیه ریشه را اندازه‌گیری کنید",stepOneText:"عمق نمونه‌برداری و روش اندازه‌گیری را ثبت کنید.",
    stepTwo:"پارامترهای سامانه قطره‌ای را بررسی کنید",stepTwoText:"دبی قطره‌چکان و تعداد قطره‌چکان هر درخت.",stepThree:"منبع Kc را مشخص کنید",stepThreeText:"مقدار محلی یا مرجع و مرحله رشد را ثبت کنید.",reviewInputs:"بازبینی داده‌های ورودی",
    farmEyebrow:"پایه تصمیم‌های زراعی",farmPageTitle:"پروفایل مزرعه",farmPageSub:"مشخصات مکانی، محصول، خاک و سامانه آبیاری را ثبت کنید.",demoData:"داده نمایشی",
    farmIdentity:"شناسه مزرعه",locationCrop:"موقعیت و محصول",farmName:"نام مزرعه",location:"موقعیت",latitude:"عرض جغرافیایی",longitude:"طول جغرافیایی",elevation:"ارتفاع از سطح دریا (m)",crop:"محصول",cultivar:"رقم",palmAge:"سن نخل (سال)",
    soilProperties:"ویژگی‌های خاک",soilWaterParams:"پارامترهای آب خاک",rootDepth:"عمق مؤثر ریشه (m)",depletionFraction:"ضریب تخلیه مجاز (p)",kc:"ضریب گیاهی (Kc)",kcSource:"منبع Kc",
    irrigationSystem:"سامانه آبیاری",dripParams:"مشخصات قطره‌ای",method:"روش آبیاری",emitterFlow:"دبی هر قطره‌چکان (L/h)",emittersPerPalm:"تعداد قطره‌چکان هر نخل",efficiency:"راندمان کاربرد آب (۰ تا ۱)",density:"تراکم (نخل در هکتار)",area:"مساحت (هکتار)",
    profileSaveNote:"در نسخه نمایشی، اطلاعات فقط در همین مرورگر نگهداری می‌شود.",saveProfile:"ذخیره پروفایل",whyInputsMatter:"چرا این اطلاعات مهم‌اند؟",
    whyInputsText:"محاسبه TAW و RAW به FC، WP، عمق ریشه و ضریب p وابسته است. ارتفاع محل نیز در برآورد فشار و تابش ورودی ET₀ اثر دارد.",
    inputCaution:"مقادیر خاک و Kc باید از اندازه‌گیری یا منبع معتبر محلی بیایند؛ مقادیر پیش‌فرض صرفاً برای نمونه هستند.",
    planEyebrow:"برنامه‌ریزی مبتنی بر تراز آب",planTitle:"برنامه آبیاری",planSub:"ورودی‌ها را بررسی کنید و خروجی مدل را همراه با فرض‌ها ببینید.",notOperational:"غیرعملیاتی · نمونه",
    planInputs:"ورودی‌های محاسبه",soilWaterBalance:"تراز آب ناحیه ریشه",currentDepletion:"تخلیه اولیه (mm)",dailyEtc:"ETc روزانه (mm/day)",rainfall:"بارش روزانه (mm)",areaSqm:"مساحت مزرعه (m²)",
    applicationEfficiency:"راندمان کاربرد (۰ تا ۱)",effectiveRainFraction:"ضریب بارش مؤثر",taw:"آب قابل استفاده کل TAW (mm)",pFraction:"ضریب تخلیه مجاز p",safetyMargin:"حاشیه ایمنی (mm)",planDate:"تاریخ شروع",
    planDemoNote:"در حساب متصل، برنامه در سرور ذخیره می‌شود؛ بدون حساب فقط محاسبه نمونه انجام می‌شود.",calculatePlan:"محاسبه سناریو",modelOutput:"خروجی مدل",resultPlaceholder:"نتیجه محاسبه اینجا نمایش داده می‌شود",
    resultPlaceholderText:"ورودی‌ها را بررسی و محاسبه سناریو را اجرا کنید. در حالت متصل، برنامه در حساب شما ذخیره می‌شود.",
    modelLimitTitle:"محدودیت علمی مدل:",modelLimitText:"این نسخه از مدل سطل یکنواخت ناحیه ریشه استفاده می‌کند؛ توزیع رطوبت زیر قطره‌چکان، لایه‌بندی خاک، رواناب، صعود موئینگی و تنش واقعی گیاه را شبیه‌سازی نمی‌کند. خروجی، فرمان آبیاری خودکار نیست.",
    observationEyebrow:"پایش مزرعه",observationTitle:"ثبت مشاهدات خاک",observationSub:"اندازه‌گیری‌ها را با عمق، روش و مبنای EC ثبت کنید.",newObservation:"+ مشاهده جدید",newRecord:"ثبت داده جدید",soilMeasurement:"اندازه‌گیری رطوبت خاک",
    measurementDate:"تاریخ مشاهده",vwc:"رطوبت حجمی (m³/m³)",depletion:"تخلیه ناحیه ریشه (mm)",ecValue:"هدایت الکتریکی (dS/m)",ecBasis:"مبنای EC",depth:"عمق نمونه‌برداری (cm)",methodSensor:"روش / شناسه حسگر",notes:"یادداشت",
    ecCaution:"ECe و ECw را با هم مخلوط نکنید.",saveObservation:"ذخیره مشاهده",goodMeasurement:"یک اندازه‌گیری قابل استفاده",measurementGuide:"برای تفسیر درست، زمان، عمق، روش اندازه‌گیری و محل نمونه‌برداری را ثبت کنید. یک مقدار VWC بدون مشخص بودن عمق، نماینده کل ناحیه ریشه نیست.",
    guideOne:"عمق مشخص",guideOneText:"مثلاً ۳۰ سانتی‌متر",guideTwo:"روش مشخص",guideTwoText:"حسگر یا روش آزمایشگاهی",guideThree:"مبنای EC مشخص",guideThreeText:"ECe، ECw یا نامشخص",
    recentRecords:"آخرین ورودی‌ها",observationLog:"دفتر ثبت مشاهدات",sessionOnly:"فقط این نشست",noObservations:"هنوز مشاهده‌ای ثبت نشده است.",noObservationsText:"پس از ثبت اولین اندازه‌گیری، سوابق این نشست در این بخش دیده می‌شوند.",
    assistantEyebrow:"راهنمای تصمیم‌گیری",assistantTitle:"دستیار زراعی",assistantSub:"پاسخ‌های محاسباتی شفاف، با اعلام داده‌های لازم و محدودیت‌ها.",rulesEngine:"موتور محاسباتی",assistantOnline:"راهنمای محاسباتی · بدون کنترل تجهیزات",
    assistantWelcome:"سلام! برای ارزیابی علمی آبیاری می‌توانم به محاسبه ETc، بررسی TAW و RAW و تفسیر ورودی‌های خاک کمک کنم. برای شروع یکی از موضوعات زیر را انتخاب کنید.",
    assistantCaveat:"این نسخه پاسخ‌گوی قانون‌محور است؛ مدل زبانی یا مشاوره میدانی جایگزین نشده است.",promptEtc:"ETc چیست؟",promptRaw:"آستانه RAW را توضیح بده",promptData:"چه داده‌هایی کم است؟",
    chatPlaceholder:"سؤال خود را بنویسید...",contextTitle:"زمینه فعلی",contextFarm:"نخلستان مضافتی بم",contextCrop:"محصول",contextDatePalm:"خرمای مضافتی",contextMethod:"روش آبیاری",contextDrip:"قطره‌ای",contextKc:"Kc نمونه",contextSoil:"پارامتر خاک",editContext:"ویرایش اطلاعات مزرعه",
    historyEyebrow:"ردیابی و شفافیت",historyTitle:"سوابق و گزارش‌ها",historySub:"تاریخچه تصمیم‌ها، ورودی‌ها و منبع داده را دنبال کنید.",demoHistory:"نمونه تاریخی",irrigationCount:"تعداد رخداد آبیاری",events:"رخداد",soilCount:"مشاهدات خاک",records:"ثبت",planCount:"برنامه‌های ذخیره‌شده",plans:"برنامه",waterRecorded:"حجم آب ثبت‌شده",sampleHistory:"نمونه نمایشی",timeline:"خط زمانی",recentActivity:"فعالیت‌های اخیر",
    eventIrrigation:"ثبت رخداد آبیاری",eventIrrigationText:"آبیاری قطره‌ای · ۱۲ mm خالص · داده ساختگی",eventSoil:"ثبت مشاهده خاک",eventPlan:"ایجاد برنامه آبیاری",eventPlanText:"مدل سطل ناحیه ریشه · وضعیت پیشنهادی",recorded:"ثبت شده",proposed:"پیشنهادی",
    footerDisclaimer:"ابزار پشتیبان تصمیم است؛ نه جایگزین اندازه‌گیری و قضاوت متخصص.",connection:"حساب کاربری",settingsTitle:"ورود به VariaJarvis",settingsIntro:"با ایمیل خود وارد شوید یا یک حساب کاربری بسازید. اتصال به مزرعه شما پس از ورود به‌صورت خودکار برقرار می‌شود.",
    emailLabel:"ایمیل",passwordLabel:"رمز عبور",tokenNote:"رمز عبور مستقیماً به Supabase Auth ارسال می‌شود؛ توکن نشست فقط در حافظه نشست همین مرورگر نگهداری می‌شود.",
    navWeather:"هواشناسی",weatherEyebrow:"داده‌های اقلیمی منبع‌دار",weatherTitle:"هواشناسی و ET₀",weatherSub:"داده تاریخی روزانه NASA POWER برای مختصات مزرعه فعال.",historicalOnly:"فقط داده تاریخی",weatherSourceLabel:"منبع داده",weatherRequestTitle:"دریافت داده روزانه",weatherFarmCoords:"مختصات مزرعه",weatherDelayNote:"داده روزانه NASA POWER ممکن است با چند روز تأخیر منتشر شود؛ در صورت نبود داده، تاریخ قدیمی‌تری انتخاب کنید.",weatherNoKcNeeded:"برای دریافت هواشناسی و ET₀ نیازی به حدس Kc یا پارامتر خاک نیست.",loadWeather:"دریافت داده هواشناسی",weatherResult:"نتیجه دریافت",weatherPlaceholder:"هنوز داده‌ای دریافت نشده است",weatherPlaceholderText:"پس از انتخاب تاریخ و دریافت موفق، مقادیر منبع‌دار در این بخش نمایش داده می‌شوند.",weatherVariables:"متغیرهای روزانه",et0Method:"FAO-56 Penman–Monteith",meanTemp:"میانگین دما",maxMinTemp:"حداکثر / حداقل دما",rainfallDaily:"بارش روزانه",humidityMean:"رطوبت نسبی",windSpeed:"سرعت باد در ۲ متر",solarRadiation:"تابش خورشیدی",surfacePressure:"فشار سطحی",weatherGridEstimate:"برآورد شبکه‌ای",openWeather:"دریافت داده هواشناسی",weatherLoading:"در حال دریافت داده از NASA POWER…",weatherSuccess:"داده هواشناسی دریافت شد.",weatherNeedLogin:"برای دریافت داده، وارد حساب شوید و مزرعه فعال را انتخاب کنید.",weatherError:"دریافت داده ناموفق: ",weatherCaveat:"این داده شبکه‌ای است و جایگزین ایستگاه هواشناسی داخل مزرعه نیست. ET₀ تبخیر و تعرق مرجع است؛ ETc محاسبه نشده، چون Kc محلی تأییدشده نداریم.",weatherRetrieved:"زمان دریافت",weatherMissingCoords:"برای مزرعه مختصات جغرافیایی ثبت نشده است.",
    fetchWeather:"ارزیابی روزانه تاریخی NASA POWER",weatherDate:"تاریخ داده تاریخی هواشناسی",fetchingWeather:"در حال دریافت داده‌های تاریخی NASA POWER…",weatherLoaded:"ارزیابی روزانه دریافت شد. این داده تاریخی است، نه پیش‌بینی هواشناسی.",weatherNeedsFarm:"ابتدا وارد حساب شوید و مزرعه را انتخاب کنید.",weatherNeedsKc:"برای محاسبه ETc، مقدار Kc و منبع آن را در پروفایل مزرعه تکمیل کنید.",weatherFailed:"دریافت هواشناسی ناموفق: ",weatherSource:"منبع: NASA POWER؛ Kc از پروفایل مزرعه. این مقادیر را به‌عنوان پیش‌بینی آینده استفاده نکنید.",thresholdReached:"تخلیه به آستانه آبیاری رسیده است.",belowThreshold:"تخلیه هنوز به آستانه آبیاری نرسیده است.",liveNoticeTitle:"حساب کاربری متصل است.",liveNoticeBody:"اطلاعات زیر از مزرعه انتخاب‌شده و سوابق ثبت‌شده می‌آیند؛ هنوز پیش‌بینی هواشناسی یا فرمان خودکار ارائه نمی‌شود.",accountOverview:"نمای حساب کاربری",accountFarm:"مزرعه حساب کاربری",unnamedFarm:"مزرعه بدون نام",notSet:"ثبت نشده",createOrSelectFarm:"یک مزرعه بسازید یا از فهرست بالا انتخاب کنید.",latestDepletion:"آخرین تخلیه ثبت‌شده",calculatedFromProfile:"محاسبه از FC، WP، عمق ریشه و p",recordedEvents:"رخدادهای آبیاری",irrigationStatus:"وضعیت آبیاری",historicalWeather:"ارزیابی هواشناسی تاریخی",noWeatherAssessment:"هنوز ارزیابی روزانه‌ای ثبت نشده است.",liveOverviewLimit:"این خلاصه فقط داده‌های ثبت‌شده را نمایش می‌دهد؛ پیش‌بینی هواشناسی یا فرمان خودکار آبیاری ارائه نمی‌کند.",noSoilObservation:"هنوز مشاهده خاک ثبت نشده است.",addSoilData:"برای محاسبه آستانه، FC، WP، عمق ریشه، p و یک مشاهده تخلیه را ثبت کنید.",insufficientData:"داده کافی برای ارزیابی آستانه وجود ندارد.",viewHistory:"مشاهده سوابق",realDataLabel:"ثبت داده واقعی",recordIrrigationTitle:"ثبت رخداد آبیاری",eventDate:"تاریخ آبیاری",netDepth:"عمق خالص (mm)",grossDepth:"عمق ناخالص (mm)",volumeLiters:"حجم آب (L)",durationMinutes:"مدت آبیاری (دقیقه)",irrigationMethod:"روش آبیاری",selectMethod:"انتخاب کنید",dripMethod:"قطره‌ای",surfaceMethod:"سطحی",sprinklerMethod:"بارانی",otherMethod:"سایر",notes:"یادداشت",saveEvent:"ذخیره رخداد",farmOnlyNote:"اطلاعات فقط برای مزرعه انتخاب‌شده ذخیره می‌شود.",accountData:"داده حساب کاربری",basedOnEvents:"بر اساس رخدادهای ثبت‌شده",selectFarm:"مزرعه را انتخاب کنید",signInSelectFarm:"برای مشاهده سوابق، وارد حساب شوید و یک مزرعه انتخاب کنید.",noFarmHistory:"هنوز سابقه‌ای برای این مزرعه ثبت نشده است.",loadingFarmRecords:"در حال دریافت سوابق مزرعه…",loadHistoryFailed:"دریافت سوابق ناموفق: ",savingEvent:"در حال ذخیره رخداد…",eventSaved:"رخداد آبیاری در سوابق مزرعه ذخیره شد.",saveFailed:"ذخیره ناموفق: ",irrigationEventTitle:"رخداد آبیاری",soilObservationTitle:"مشاهده خاک",irrigationPlanTitle:"برنامه آبیاری",accountDataBadge:"داده واقعی حساب",historyFromApi:"دریافت‌شده از API",awaitingFarm:"در انتظار انتخاب مزرعه",cancel:"انصراف",signIn:"ورود",signUp:"ساخت حساب",signOut:"خروج از حساب"
  };
  const en = {
    skip:"Skip to main content",brandTag:"Smart irrigation copilot",workspace:"FARM WORKSPACE",
    navOverview:"Overview",navFarm:"Farm profile",navIrrigation:"Irrigation plan",navObservations:"Soil observations",navAssistant:"Agronomy assistant",navHistory:"History & reports",
    needHelp:"Getting started",helpText:"Complete your farm profile.",workspacePlan:"Preview build",crumbProduct:"VariaJarvis",demoMode:"DEMO ENVIRONMENT",
    overviewEyebrow:"INTELLIGENT WATER MANAGEMENT",greeting:"Hello, how is your farm today?",overviewSub:"See water status, soil inputs and the next irrigation decision in one place.",
    bamLocation:"Bam, Kerman",demoNoticeTitle:"This is an interactive preview.",demoNoticeBody:"The farm and all displayed values are synthetic demo data; they are not recommendations for real irrigation.",connectApi:"Connect API",
    activeFarm:"ACTIVE FARM · REFERENCE SCENARIO",farmTitle:"Bam Mazafati Date Farm",farmDescription:"Mature fruit-bearing palms · Drip irrigation · Hot-arid climate",cropTag:"Mazafati date",irrigationTag:"Drip",climateTag:"Hot-arid",
    todaySignals:"Today's indicators",todaySignalsSub:"Sample metrics illustrating product capabilities",sampleData:"SAMPLE DATA",
    et0Label:"Reference evapotranspiration",et0Foot:"ET₀ · illustrative calculation",etcLabel:"Crop water demand",etcFoot:"ETc · illustrative Kc = 0.9",
    depletionLabel:"Root-zone water depletion",depletionFoot:"Against RAW threshold = 60",decisionLabel:"Irrigation model status",decisionValue:"Review irrigation need",decisionFoot:"Allowable depletion threshold crossed",
    decisionEyebrow:"MODEL DECISION SUPPORT",decisionTitle:"Review irrigation timing",reviewRequired:"REVIEW REQUIRED",
    decisionIntro:"In this sample scenario, root-zone depletion has crossed the RAW threshold. Review soil inputs and the drip system before taking action.",
    rootDepletion:"Current depletion",rawThreshold:"RAW threshold",rootWater:"Total available water (TAW)",availableWater:"Available water reserve",depleted:"depleted",fieldCapacity:"Field capacity",rawMark:"RAW threshold",wiltingPoint:"Permanent wilting point",
    viewPlan:"Review irrigation plan",addObservation:"Add soil observation",methodNote:"The current model assumes a uniform root zone and does not simulate the localized drip wetting pattern.",
    farmReadiness:"FARM DATA READINESS",completeProfile:"Farm profile",profilePrompt:"Complete these details to improve the estimates.",
    locationKnown:"Geographic location",cropKnown:"Crop and cultivar",soilKnown:"Basic soil properties",sensorKnown:"Sensor or sampling data",registered:"Provided",notProvided:"Not provided",completeFarm:"Complete farm profile",
    waterBalance:"SOIL WATER BALANCE",depletionTrend:"Root-zone depletion trend",illustrative:"ILLUSTRATIVE",depletionSeries:"Sample depletion",rawSeries:"RAW threshold",rawAxis:"RAW 60",
    chartDisclaimer:"This chart is illustrative UI content; it is not derived from sensors or daily observations.",
    nextSteps:"NEXT STEPS",improveDecision:"Improve decision confidence",stepOne:"Measure root-zone moisture",stepOneText:"Record sampling depth and measurement method.",
    stepTwo:"Check the drip system parameters",stepTwoText:"Emitter discharge and number of emitters per palm.",stepThree:"Document the Kc source",stepThreeText:"Record local or reference value and growth stage.",reviewInputs:"Review farm inputs",
    farmEyebrow:"FOUNDATION FOR AGRONOMIC DECISIONS",farmPageTitle:"Farm profile",farmPageSub:"Record location, crop, soil and irrigation-system details.",demoData:"DEMO DATA",
    farmIdentity:"FARM IDENTITY",locationCrop:"Location & crop",farmName:"Farm name",location:"Location",latitude:"Latitude",longitude:"Longitude",elevation:"Elevation (m)",crop:"Crop",cultivar:"Cultivar",palmAge:"Palm age (years)",
    soilProperties:"SOIL PROPERTIES",soilWaterParams:"Soil-water parameters",rootDepth:"Effective root depth (m)",depletionFraction:"Allowable depletion fraction (p)",kc:"Crop coefficient (Kc)",kcSource:"Kc source",
    irrigationSystem:"IRRIGATION SYSTEM",dripParams:"Drip parameters",method:"Irrigation method",emitterFlow:"Emitter flow (L/h)",emittersPerPalm:"Emitters per palm",efficiency:"Application efficiency (0–1)",density:"Planting density (palms/ha)",area:"Area (ha)",
    profileSaveNote:"In preview mode, profile values stay in this browser session.",saveProfile:"Save profile",whyInputsMatter:"Why these inputs matter",
    whyInputsText:"TAW and RAW depend on FC, WP, root depth and depletion fraction p. Site elevation also affects pressure and clear-sky radiation inputs for ET₀.",
    inputCaution:"Soil and Kc values should come from measurements or a relevant local source; defaults are illustrative only.",
    planEyebrow:"WATER-BALANCE-BASED SCHEDULING",planTitle:"Irrigation plan",planSub:"Review inputs and inspect model outputs with their assumptions.",notOperational:"NON-OPERATIONAL · DEMO",
    planInputs:"CALCULATION INPUTS",soilWaterBalance:"Root-zone water balance",currentDepletion:"Initial depletion (mm)",dailyEtc:"Daily ETc (mm/day)",rainfall:"Daily rainfall (mm)",areaSqm:"Farm area (m²)",
    applicationEfficiency:"Application efficiency (0–1)",effectiveRainFraction:"Effective rainfall fraction",taw:"Total available water TAW (mm)",pFraction:"Allowable depletion fraction p",safetyMargin:"Safety margin (mm)",planDate:"Start date",
    planDemoNote:"With a connected account, the plan is saved to the server; without an account, only a local demo is calculated.",calculatePlan:"Calculate scenario",modelOutput:"MODEL OUTPUT",resultPlaceholder:"Your calculation will appear here",
    resultPlaceholderText:"Review the inputs and calculate a scenario. When connected, the plan is saved to your account.",
    modelLimitTitle:"Model limitation:",modelLimitText:"This version uses a uniform root-zone bucket. It does not simulate drip wetting geometry, layered soil, runoff, capillary rise or actual crop stress. Output is not an automatic irrigation command.",
    observationEyebrow:"FIELD MONITORING",observationTitle:"Soil observations",observationSub:"Record measurements with depth, method and EC basis.",newObservation:"+ New observation",newRecord:"NEW DATA ENTRY",soilMeasurement:"Soil moisture measurement",
    measurementDate:"Observation date",vwc:"Volumetric water content (m³/m³)",depletion:"Root-zone depletion (mm)",ecValue:"Electrical conductivity (dS/m)",ecBasis:"EC basis",depth:"Sampling depth (cm)",methodSensor:"Method / sensor ID",notes:"Notes",
    ecCaution:"Do not mix ECe and ECw.",saveObservation:"Save observation",goodMeasurement:"A useful measurement",measurementGuide:"For correct interpretation, record time, depth, measurement method and sampling location. A VWC value without depth does not represent the entire root zone.",
    guideOne:"Known depth",guideOneText:"For example, 30 cm",guideTwo:"Known method",guideTwoText:"Sensor or laboratory method",guideThree:"Known EC basis",guideThreeText:"ECe, ECw or unknown",
    recentRecords:"RECENT INPUTS",observationLog:"Observation log",sessionOnly:"THIS SESSION ONLY",noObservations:"No observations yet.",noObservationsText:"Your observations from this session will appear here after the first entry.",
    assistantEyebrow:"DECISION GUIDANCE",assistantTitle:"Agronomy assistant",assistantSub:"Transparent calculation responses with explicit inputs and limitations.",rulesEngine:"RULE-BASED ENGINE",assistantOnline:"Calculation guide · no equipment control",
    assistantWelcome:"Hello. I can help calculate ETc, review TAW and RAW, and interpret soil inputs. Choose one of the topics below to get started.",
    assistantCaveat:"This preview uses a rule-based responder; it does not pretend to be a language model or a field agronomist.",promptEtc:"What is ETc?",promptRaw:"Explain the RAW threshold",promptData:"Which inputs are missing?",
    chatPlaceholder:"Write your question...",contextTitle:"CURRENT CONTEXT",contextFarm:"Bam Mazafati Date Farm",contextCrop:"Crop",contextDatePalm:"Mazafati date palm",contextMethod:"Irrigation method",contextDrip:"Drip",contextKc:"Sample Kc",contextSoil:"Soil parameters",editContext:"Edit farm details",
    historyEyebrow:"TRACEABILITY & TRANSPARENCY",historyTitle:"History & reports",historySub:"Track decisions, inputs and data provenance.",demoHistory:"DEMO HISTORY",irrigationCount:"Irrigation events",events:"events",soilCount:"Soil observations",records:"records",planCount:"Saved plans",plans:"plans",waterRecorded:"Recorded water volume",sampleHistory:"Illustrative only",timeline:"TIMELINE",recentActivity:"Recent activity",
    eventIrrigation:"Irrigation event recorded",eventIrrigationText:"Drip irrigation · 12 mm net · synthetic data",eventSoil:"Soil observation recorded",eventPlan:"Irrigation plan created",eventPlanText:"Root-zone bucket model · proposed status",recorded:"RECORDED",proposed:"PROPOSED",
    footerDisclaimer:"Decision-support tool; not a substitute for measurement or professional judgement.",connection:"ACCOUNT",settingsTitle:"Sign in to VariaJarvis",settingsIntro:"Sign in with your email or create an account. Your farm API connection is established automatically after sign-in.",
    emailLabel:"Email",passwordLabel:"Password",tokenNote:"Your password is sent directly to Supabase Auth; the session token stays in this browser session only.",
    navWeather:"Weather",weatherEyebrow:"SOURCE-ATTRIBUTED CLIMATE DATA",weatherTitle:"Weather & ET₀",weatherSub:"Daily historical NASA POWER data for the active farm coordinates.",historicalOnly:"HISTORICAL DATA ONLY",weatherSourceLabel:"DATA SOURCE",weatherRequestTitle:"Retrieve daily data",weatherFarmCoords:"Farm coordinates",weatherDelayNote:"NASA POWER daily data can be published with a delay of several days. If unavailable, choose an earlier date.",weatherNoKcNeeded:"Weather and ET₀ retrieval does not require guessing Kc or soil parameters.",loadWeather:"Get weather data",weatherResult:"RETRIEVAL RESULT",weatherPlaceholder:"No data retrieved yet",weatherPlaceholderText:"Choose a date and retrieve data to display source-attributed values here.",weatherVariables:"DAILY VARIABLES",et0Method:"FAO-56 Penman–Monteith",meanTemp:"Mean temperature",maxMinTemp:"Maximum / minimum temperature",rainfallDaily:"Daily precipitation",humidityMean:"Mean relative humidity",windSpeed:"Wind speed at 2 m",solarRadiation:"Solar radiation",surfacePressure:"Surface pressure",weatherGridEstimate:"Gridded estimate",openWeather:"Get weather data",weatherLoading:"Retrieving data from NASA POWER…",weatherSuccess:"Weather data retrieved.",weatherNeedLogin:"Sign in and select an active farm to retrieve data.",weatherError:"Weather retrieval failed: ",weatherCaveat:"Gridded data are not a substitute for an on-farm weather station. ET₀ is reference evapotranspiration; ETc is not calculated because no locally validated Kc is available.",weatherRetrieved:"Retrieved at",weatherMissingCoords:"The selected farm has no saved geographic coordinates.",
    fetchWeather:"Run historical NASA POWER daily assessment",weatherDate:"Historical weather data date",fetchingWeather:"Fetching historical NASA POWER data…",weatherLoaded:"Daily assessment retrieved. This is historical data, not a weather forecast.",weatherNeedsFarm:"Sign in and select a farm first.",weatherNeedsKc:"Enter Kc and its source in the farm profile to calculate ETc.",weatherFailed:"Weather request failed: ",weatherSource:"Source: NASA POWER; Kc from farm profile. Do not treat these values as a future forecast.",thresholdReached:"Root-zone depletion has reached the irrigation threshold.",belowThreshold:"Root-zone depletion is below the irrigation threshold.",liveNoticeTitle:"Your account is connected.",liveNoticeBody:"The information below comes from the selected farm and its saved records; no weather forecast or automatic irrigation command is provided.",accountOverview:"Account overview",accountFarm:"ACCOUNT FARM",unnamedFarm:"Unnamed farm",notSet:"Not provided",createOrSelectFarm:"Create a farm or select one from the list above.",latestDepletion:"Latest recorded depletion",calculatedFromProfile:"Calculated from FC, WP, root depth and p",recordedEvents:"Irrigation events",irrigationStatus:"Irrigation status",historicalWeather:"Historical weather assessment",noWeatherAssessment:"No daily assessment has been run yet.",liveOverviewLimit:"This summary displays saved records only; it does not provide a weather forecast or automatic irrigation command.",noSoilObservation:"No soil observation has been recorded yet.",addSoilData:"To calculate the threshold, enter FC, WP, root depth, p and a depletion observation.",insufficientData:"Not enough data to assess the irrigation threshold.",viewHistory:"View history",realDataLabel:"LIVE RECORD",recordIrrigationTitle:"Record irrigation event",eventDate:"Irrigation date",netDepth:"Net depth (mm)",grossDepth:"Gross depth (mm)",volumeLiters:"Water volume (L)",durationMinutes:"Duration (minutes)",irrigationMethod:"Irrigation method",selectMethod:"Select",dripMethod:"Drip",surfaceMethod:"Surface",sprinklerMethod:"Sprinkler",otherMethod:"Other",notes:"Notes",saveEvent:"Save event",farmOnlyNote:"This record is saved only to the selected farm.",accountData:"Account data",basedOnEvents:"From saved irrigation events",selectFarm:"Select a farm",signInSelectFarm:"Sign in and select a farm to view records.",noFarmHistory:"No records have been saved for this farm yet.",loadingFarmRecords:"Loading farm records…",loadHistoryFailed:"Could not load farm history: ",savingEvent:"Saving irrigation event…",eventSaved:"Irrigation event saved to farm history.",saveFailed:"Save failed: ",irrigationEventTitle:"Irrigation event",soilObservationTitle:"Soil observation",irrigationPlanTitle:"Irrigation plan",accountDataBadge:"ACCOUNT DATA",historyFromApi:"LOADED FROM API",awaitingFarm:"AWAITING FARM",cancel:"Cancel",signIn:"Sign in",signUp:"Create account",signOut:"Sign out"
  };
  const dict = () => state.locale === "fa" ? fa : en;
  const t = key => dict()[key] || key;
  const isFa = () => state.locale === "fa";
  const navKeys = {overview:"navOverview",weather:"navWeather",farm:"navFarm",irrigation:"navIrrigation",observations:"navObservations",assistant:"navAssistant",history:"navHistory"};

  function toast(message) {
    const el = $("#toast"); el.textContent = message; el.classList.add("show");
    clearTimeout(toast.timer); toast.timer = setTimeout(() => el.classList.remove("show"), 3200);
  }
  function applyLocale() {
    document.documentElement.lang = state.locale;
    document.documentElement.dir = isFa() ? "rtl" : "ltr";
    $$("[data-i18n]").forEach(el => { const key = el.dataset.i18n; if (dict()[key]) el.textContent = dict()[key]; });
    $("#languageToggle").textContent = isFa() ? "EN" : "فا";
    $("#languageToggle").setAttribute("aria-label", isFa() ? "Switch to English" : "تغییر زبان به فارسی");
    $("#chatInput").placeholder = t("chatPlaceholder");
    const page = $(".view.active")?.dataset.view || "overview";
    $("#currentCrumb").textContent = t(navKeys[page]);
    $("#todayLabel").textContent = new Intl.DateTimeFormat(isFa() ? "fa-IR" : "en-GB",{year:"numeric",month:"long",day:"numeric"}).format(new Date());
    store.setItem("vj_locale",state.locale);
    const now=new Date();
    $("#todayLabel").textContent=new Intl.DateTimeFormat(isFa()?"fa-IR":"en-US",{dateStyle:"full"}).format(now);
    renderOverview();
    renderHistory();
  }
  function navigate(page) {
    if (!navKeys[page]) return;
    $$(".view").forEach(view => { const active = view.dataset.view === page; view.hidden = !active; view.classList.toggle("active",active); });
    $$(".nav-item").forEach(button => { const active = button.dataset.page === page; button.classList.toggle("active",active); if (active) button.setAttribute("aria-current","page"); else button.removeAttribute("aria-current"); });
    $("#currentCrumb").textContent = t(navKeys[page]);
    closeMobileMenu();
    window.scrollTo({top:0,behavior:matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth"});
  }
  function openSettings() {
    state.returnFocus = document.activeElement;
    $("#settingsModal").hidden = false;
    $("#settingsForm").elements.email.focus();
    $("#disconnectApi").hidden = !state.token;
    $("#settingsFeedback").textContent = "";
  }
  function closeSettings() {
    $("#settingsModal").hidden = true;
    if (state.returnFocus?.focus) state.returnFocus.focus();
  }
  async function authRequest(path, payload) {
    const response = await fetch(SUPABASE_URL + path, {
      method:"POST",
      headers:{"Content-Type":"application/json","apikey":SUPABASE_PUBLISHABLE_KEY},
      body:JSON.stringify(payload)
    });
    const body = await response.json().catch(()=>null);
    if (!response.ok) throw new Error(body?.msg || body?.message || body?.error_description || ("Auth HTTP "+response.status));
    return body || {};
  }
  function clearUserData(){
    const preferredFarmId=store.getItem("vj_farm_id")||"";
    state.connected=false;state.farms=[];state.activeFarmId=preferredFarmId;state.activeFarm=null;state.observations=[];state.irrigationEvents=[];state.irrigationPlans=[];state.historySummary=null;state.lastAssessment=null;
    setConnectionState(false);renderFarmSelector();clearFarmForm();clearPlanInputs();renderObservations();renderHistory();
  }
  function saveAuthSession(session) {
    state.token = session.access_token || "";
    state.refreshToken = session.refresh_token || "";
    if (!state.token) throw new Error("Supabase did not return an access token.");
    store.setItem("vj_token",state.token);
    if (state.refreshToken) store.setItem("vj_refresh_token",state.refreshToken);
    else store.removeItem("vj_refresh_token");
  }
  async function refreshAuthSession() {
    if (!state.refreshToken) {
      state.token = "";
      store.removeItem("vj_token");
      return false;
    }
    try {
      const session = await authRequest("/auth/v1/token?grant_type=refresh_token",{refresh_token:state.refreshToken});
      saveAuthSession(session);
      return true;
    } catch (_) {
      state.token = ""; state.refreshToken = "";
      store.removeItem("vj_token"); store.removeItem("vj_refresh_token");
      return false;
    }
  }
  async function apiRequest(path, options={}, retry=true) {
    if (!state.token) throw new Error(isFa() ? "ابتدا وارد حساب کاربری شوید." : "Please sign in first.");
    const response = await fetch(state.apiBase.replace(/\/+$/,"")+path,{
      ...options,
      headers:{"Accept":"application/json",...(options.body?{"Content-Type":"application/json"}:{}),"Authorization":"Bearer "+state.token,...(options.headers||{})}
    });
    if (response.status === 401 && retry) {
      if (await refreshAuthSession()) return apiRequest(path,options,false);
      state.activeFarmId="";state.activeFarm=null;state.farms=[];state.observations=[];state.irrigationEvents=[];state.irrigationPlans=[];state.historySummary=null;
      store.removeItem("vj_farm_id");
      setConnectionState(false);
      renderFarmSelector();renderObservations();renderHistory();clearFarmForm();
    }
    const body = response.status === 204 ? null : await response.json().catch(()=>null);
    if (!response.ok) {
      const detail = body?.detail || ("HTTP "+response.status);
      throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
    }
    return body;
  }
  async function connectWithSession() {
    const preferredFarmId=state.activeFarmId||store.getItem("vj_farm_id")||"";
    const result = await apiRequest("/v1/farms");
    state.farms = Array.isArray(result?.items) ? result.items : [];
    state.activeFarmId = state.farms.some(farm=>farm.id===preferredFarmId)
      ? preferredFarmId : (state.farms.length===1 ? state.farms[0].id : "");
    state.activeFarm=null;
    state.observations=[];state.irrigationEvents=[];state.irrigationPlans=[];state.historySummary=null;state.lastAssessment=null;
    if(state.activeFarmId)store.setItem("vj_farm_id",state.activeFarmId);
    else store.removeItem("vj_farm_id");
    setConnectionState(true);
    renderFarmSelector();
    clearFarmForm();clearPlanInputs();
    renderObservations();
    renderHistory();
    if(state.activeFarmId)await loadFarm(state.activeFarmId);
    return state.farms.length;
  }
  async function signIn() {
    const form=$("#settingsForm"), feedback=$("#settingsFeedback");
    const email=form.elements.email.value.trim(), password=form.elements.password.value;
    if(!email || password.length<8){feedback.textContent=isFa()?"ایمیل و رمز عبور معتبر وارد کنید.":"Enter a valid email and password (at least 8 characters).";return;}
    feedback.textContent=isFa()?"در حال ورود…":"Signing in…";
    try{
      const session=await authRequest("/auth/v1/token?grant_type=password",{email,password});
      clearUserData();
      saveAuthSession(session);
      const count=await connectWithSession();
      feedback.textContent=isFa()?"ورود موفق؛ "+count+" مزرعه در حساب شما پیدا شد.":"Signed in; "+count+" farm(s) found.";
      toast(feedback.textContent); closeSettings();
    }catch(error){setConnectionState(false);feedback.textContent=(isFa()?"ورود ناموفق: ":"Sign-in failed: ")+error.message;}
  }
  async function signUp() {
    const form=$("#settingsForm"), feedback=$("#settingsFeedback");
    if(state.token){feedback.textContent=isFa()?"برای ساخت حساب جدید، ابتدا از حساب فعلی خارج شوید.":"Sign out before creating another account.";return;}
    const email=form.elements.email.value.trim(), password=form.elements.password.value;
    if(!email || password.length<8){feedback.textContent=isFa()?"ایمیل معتبر و رمز عبور حداقل ۸ کاراکتری وارد کنید.":"Enter a valid email and a password of at least 8 characters.";return;}
    feedback.textContent=isFa()?"در حال ساخت حساب…":"Creating account…";
    try{
      const result=await authRequest("/auth/v1/signup?redirect_to="+encodeURIComponent(window.location.origin+"/"),{email,password});
      if(result.access_token){clearUserData();saveAuthSession(result);await connectWithSession();closeSettings();toast(isFa()?"حساب ساخته و وارد شدید.":"Account created and signed in.");}
      else{feedback.textContent=isFa()?"حساب ایجاد شد. برای فعال‌سازی، لینک تأیید ارسال‌شده به ایمیل را باز کنید.":"Account created. Open the confirmation link sent to your email to activate it.";}
    }catch(error){feedback.textContent=(isFa()?"ثبت‌نام ناموفق: ":"Sign-up failed: ")+error.message;}
  }
  async function disconnectApi() {
    if(state.token){try{await fetch(SUPABASE_URL+"/auth/v1/logout",{method:"POST",headers:{"apikey":SUPABASE_PUBLISHABLE_KEY,"Authorization":"Bearer "+state.token}});}catch(_){}}
    state.token="";state.refreshToken="";state.connected=false;state.farms=[];state.activeFarmId="";state.activeFarm=null;state.observations=[];state.irrigationEvents=[];state.irrigationPlans=[];state.historySummary=null;state.lastAssessment=null;$("#disconnectApi").hidden=true;
    ["vj_token","vj_refresh_token","vj_farm_id","vj_observations","vj_demo_profile"].forEach(key=>store.removeItem(key));
    setConnectionState(false);renderFarmSelector();clearFarmForm();renderObservations();renderHistory();
    $("#settingsFeedback").textContent=isFa()?"از حساب خارج شدید.":"You have signed out.";
    toast($("#settingsFeedback").textContent);
  }
  function renderOverview(){
    const connected=state.connected;
    const active=state.activeFarm;
    $("#weatherCoordinates").value=active&&active.latitude!=null&&active.longitude!=null?Number(active.latitude).toFixed(5)+", "+Number(active.longitude).toFixed(5):"—";
    $("#overviewDemoMetrics").hidden=connected;
    $("#overviewDemoSignalsHeading").hidden=connected;
    $("#overviewDemoDashboard").hidden=connected;
    $("#overviewDemoBottom").hidden=connected;
    $("#overviewLivePanel").hidden=!connected;
    $("#connectFromNotice").hidden=connected;
    $("#demoNoticeTitle").textContent=connected?t("liveNoticeTitle"):t("demoNoticeTitle");
    $("#demoNoticeBody").textContent=connected?t("liveNoticeBody"):t("demoNoticeBody");
    if(!connected){
      $("#overviewLocationChip").textContent=t("bamLocation");
      $("#overviewFarmKicker").textContent=t("activeFarm");
      $("#overviewFarmTitle").textContent=t("farmTitle");
      $("#overviewFarmDescription").textContent=t("farmDescription");
      $("#overviewCropTag").textContent=t("cropTag");
      $("#overviewIrrigationTag").textContent=t("irrigationTag");
      $("#overviewClimateTag").textContent=t("climateTag");
      return;
    }
    const farm=state.activeFarm,profile=farm?.profile||{},obs=state.observations[0],summary=state.historySummary||{};
    const fmt=n=>Number(n).toLocaleString(isFa()?"fa-IR":"en-US",{maximumFractionDigits:1});
    if(!farm){
      $("#overviewLocationChip").textContent=t("notSet");
      $("#overviewFarmKicker").textContent=t("accountFarm");
      $("#overviewFarmTitle").textContent=t("selectFarm");
      $("#overviewFarmDescription").textContent=t("createOrSelectFarm");
      $("#overviewCropTag").textContent=t("notSet");
      $("#overviewIrrigationTag").textContent=t("notSet");
      $("#overviewClimateTag").textContent=t("notSet");
      $("#overviewLiveTitle").textContent=t("selectFarm");
      $("#overviewDepletion").textContent="—";$("#overviewDepletionDate").textContent=t("noSoilObservation");
      $("#overviewRaw").textContent="—";$("#overviewEvents").textContent="0";$("#overviewWater").textContent="0";
      $("#overviewDecision").textContent=t("insufficientData");$("#overviewDecisionNote").textContent=t("createOrSelectFarm");
      $("#overviewWeather").textContent="—";$("#overviewWeatherNote").textContent=t("noWeatherAssessment");
      return;
    }
    const location=farm.location_name||(farm.latitude!=null&&farm.longitude!=null?String(farm.latitude)+", "+String(farm.longitude):t("notSet"));
    const crop=farm.crop||profile.crop||t("notSet"),cultivar=farm.cultivar||profile.cultivar||"";
    $("#overviewLocationChip").textContent=location;
    $("#overviewFarmKicker").textContent=t("accountFarm");
    $("#overviewFarmTitle").textContent=farm.name||t("unnamedFarm");
    $("#overviewFarmDescription").textContent=[location,crop,cultivar].filter(Boolean).join(" · ");
    $("#overviewCropTag").textContent=cultivar||crop;
    $("#overviewIrrigationTag").textContent=profile.irrigation_method||farm.irrigation_method||t("notSet");
    $("#overviewClimateTag").textContent=profile.climate||t("notSet");
    $("#overviewLiveTitle").textContent=farm.name||t("unnamedFarm");
    const depletion=obs?.depletion_mm==null?null:Number(obs.depletion_mm);
    const soilReady=["theta_fc","theta_wp","root_depth_m","depletion_fraction_p"].every(key=>profile[key]!=null);
    const taw=soilReady?1000*(Number(profile.theta_fc)-Number(profile.theta_wp))*Number(profile.root_depth_m):null;
    const raw=taw==null?null:taw*Number(profile.depletion_fraction_p);
    $("#overviewDepletion").textContent=depletion==null?"—":fmt(depletion);
    $("#overviewDepletionDate").textContent=obs?formatRecordDate(obs.observed_at):t("noSoilObservation");
    $("#overviewRaw").textContent=raw==null?"—":fmt(raw);
    $("#overviewEvents").textContent=fmt(summary.irrigation_event_count||0);
    $("#overviewWater").textContent=fmt((Number(summary.recorded_irrigation_volume_liters)||0)/1000);
    if(depletion!=null&&raw!=null){
      $("#overviewDecision").textContent=depletion>=raw?t("thresholdReached"):t("belowThreshold");
      $("#overviewDecisionNote").textContent=fmt(depletion)+" mm / RAW "+fmt(raw)+" mm";
    }else{
      $("#overviewDecision").textContent=t("insufficientData");
      $("#overviewDecisionNote").textContent=t("addSoilData");
    }
    if(state.lastAssessment){
      const assessment=state.lastAssessment,et0=Number(assessment.et0?.et0_mm_day),etc=assessment.etc?.etc_mm_day;
      $("#overviewWeather").textContent=Number.isFinite(et0)?(etc==null?"ET₀ "+fmt(et0)+" mm/day":"ET₀ "+fmt(et0)+" · ETc "+fmt(Number(etc))+" mm/day"):"—";
      $("#overviewWeatherNote").textContent=assessment.date+" · "+(assessment.weather?.source||"NASA POWER")+" · "+(isFa()?"داده تاریخی، نه پیش‌بینی":"Historical data, not a forecast");
    }else{
      $("#overviewWeather").textContent="—";$("#overviewWeatherNote").textContent=t("noWeatherAssessment");
    }
  }
  function setConnectionState(connected) {
    state.connected = connected;
    $(".demo-pill").classList.toggle("connected-pill",connected);
    $(".demo-pill span").textContent = connected ? (isFa() ? "اتصال API برقرار" : "API CONNECTED") : t("demoMode");
    $(".demo-pill i").style.background = connected ? "#6d9d76" : "";
    renderOverview();
  }
  async function testConnection() {
    const feedback=$("#settingsFeedback");
    feedback.textContent=isFa()?"در حال بررسی اتصال…":"Checking connection…";
    try{const count=await connectWithSession();feedback.textContent=isFa()?"اتصال موفق؛ "+count+" مزرعه پیدا شد.":"Connected; "+count+" farm(s) found.";}
    catch(error){setConnectionState(false);feedback.textContent=(isFa()?"اتصال ناموفق: ":"Connection failed: ")+error.message;}
  }
  function handleAuthCallback() {
    const hash=new URLSearchParams(window.location.hash.replace(/^#/,""));
    const access=hash.get("access_token"),refresh=hash.get("refresh_token");
    if(access&&refresh){clearUserData();saveAuthSession({access_token:access,refresh_token:refresh});history.replaceState(null,"",window.location.pathname+window.location.search);testConnection().then(()=>{if(state.connected)closeSettings();else openSettings();});}
    const error=hash.get("error_description");
    if(error){openSettings();$("#settingsFeedback").textContent=decodeURIComponent(error.replace(/\+/g," "));history.replaceState(null,"",window.location.pathname+window.location.search);}
  }
  function renderFarmSelector() {
    const selector = $("#farmSelector");
    selector.hidden = !state.connected;
    selector.innerHTML = '<option value="">' + (isFa() ? "انتخاب مزرعه…" : "Select a farm…") + '</option>' +
      state.farms.map(farm => {
        const duplicateName=state.farms.some(other=>other.id!==farm.id&&String(other.name||"").trim().toLowerCase()===String(farm.name||"").trim().toLowerCase());
        const location=farm.location_name||(farm.latitude!=null&&farm.longitude!=null?Number(farm.latitude).toFixed(3)+", "+Number(farm.longitude).toFixed(3):"");
        const suffix=duplicateName?(location?location+" · ":"")+farm.id.slice(0,6):"";
        const label=(farm.name||t("unnamedFarm"))+(suffix?" · "+suffix:"");
        return '<option value="' + escapeHtml(farm.id) + '">' + escapeHtml(label) + '</option>';
      }).join("");
    selector.value = state.activeFarmId || "";
  }
  function clearFarmForm() {
    $$("input", $("#farmForm")).forEach(input => { input.value = ""; });
    $("#farmFeedback").textContent = isFa() ? "برای ایجاد مزرعه، اطلاعات واقعی را وارد کنید؛ مقادیر نمونه پاک شده‌اند." : "Enter real farm details to create a farm; demo defaults have been cleared.";
  }
  function clearPlanInputs(){
    const form=$("#planForm");
    ["depletion","etc","rain","area","efficiency","rainFraction","taw","p","margin"].forEach(name=>{form.elements[name].value="";});
    form.elements.start.value=localDateISO();
    form.elements.weatherDay.value=localDateISO(-2);
  }
  function localDateISO(offsetDays=0){
    const now=new Date();now.setDate(now.getDate()+offsetDays);
    const local=new Date(now.getTime()-now.getTimezoneOffset()*60000);
    return local.toISOString().slice(0,10);
  }
  function prefillPlanInputs(farm){
    const form=$("#planForm"),profile=farm?.profile||{};
    clearPlanInputs();
    if(profile.theta_fc!=null&&profile.theta_wp!=null&&profile.root_depth_m!=null&&Number(profile.theta_fc)>Number(profile.theta_wp)){
      form.elements.taw.value=(1000*(Number(profile.theta_fc)-Number(profile.theta_wp))*Number(profile.root_depth_m)).toFixed(1);
    }
    if(profile.depletion_fraction_p!=null)form.elements.p.value=profile.depletion_fraction_p;
    if(profile.area_ha!=null)form.elements.area.value=(Number(profile.area_ha)*10000).toFixed(1);
    if(profile.irrigation_efficiency!=null)form.elements.efficiency.value=profile.irrigation_efficiency;
    if(state.observations[0]?.depletion_mm!=null)form.elements.depletion.value=state.observations[0].depletion_mm;
    const complete=["depletion","etc","area","efficiency","rainFraction","taw","p"].every(name=>form.elements[name].value!=="");
    $("#planFeedback").textContent=complete?(isFa()?"ورودی‌های موجود از پروفایل و آخرین مشاهده بارگذاری شدند؛ ETc و بارش را با منبع معتبر وارد کنید.":"Available profile inputs loaded. Enter ETc and rainfall from a documented source."):(isFa()?"فقط داده‌های موجود از پروفایل بارگذاری شدند؛ خانه‌های خالی را با اندازه‌گیری یا منبع معتبر تکمیل کنید.":"Only available profile inputs were loaded; fill blank fields using measurements or documented sources.");
  }
  async function loadFarm(farmId) {
    if (!farmId) { state.activeFarmId = "";state.activeFarm=null;state.lastAssessment=null;clearFarmForm();clearPlanInputs();state.observations=[];state.irrigationEvents=[];state.irrigationPlans=[];state.historySummary=null;renderObservations();renderHistory();return; }
    try {
      const farm = await apiRequest("/v1/farms/" + encodeURIComponent(farmId));
      state.activeFarmId = farm.id;
      state.activeFarm = farm;state.lastAssessment=null;
      state.observations=[];state.irrigationEvents=[];state.irrigationPlans=[];state.historySummary=null;
      renderObservations();renderHistory();renderOverview();
      store.setItem("vj_farm_id", farm.id);
      const values = {...(farm.profile || {}), ...farm};
      Object.entries(values).forEach(([key,value]) => {
        const input = $("#farmForm").elements.namedItem(key);
        if (input && value != null && typeof value !== "object") input.value = value;
      });
      updateFarmFeedback(farm,"loaded");
      prefillPlanInputs(farm);
      await loadFarmData(farm.id);
      prefillPlanInputs(farm);
    } catch(error) {
      $("#farmFeedback").textContent = (isFa() ? "بارگذاری ناموفق: " : "Could not load farm: ") + error.message;
    }
  }
  async function loadFarmData(farmId) {
    if(!state.connected || !farmId){renderHistory();return;}
    const feedback=$("#historyFeedback");
    feedback.textContent=t("loadingFarmRecords");
    try{
      const base="/v1/farms/"+encodeURIComponent(farmId);
      const [events,observations,plans,summary]=await Promise.all([
        apiRequest(base+"/irrigation-events"),
        apiRequest(base+"/soil-observations"),
        apiRequest(base+"/irrigation-plans"),
        apiRequest(base+"/history-summary")
      ]);
      if(state.activeFarmId!==farmId)return;
      state.irrigationEvents=events.items||[];
      state.observations=observations.items||[];
      state.irrigationPlans=plans.items||[];
      state.historySummary=summary;
      renderObservations();renderHistory();renderOverview();
      prefillPlanInputs(state.activeFarm);
      feedback.textContent="";
    }catch(error){feedback.textContent=t("loadHistoryFailed")+error.message;}
  }
  function formatRecordDate(value){
    if(!value)return "—";
    const date=new Date(value);
    if(Number.isNaN(date.getTime()))return String(value);
    return new Intl.DateTimeFormat(isFa()?"fa-IR":"en-GB",{dateStyle:"medium"}).format(date);
  }
  function renderHistory(){
    const summary=state.historySummary||{};
    const fmt=n=>Number(n||0).toLocaleString(isFa()?"fa-IR":"en-US",{maximumFractionDigits:1});
    $("#irrigationCountValue").textContent=fmt(summary.irrigation_event_count);
    $("#soilCountValue").textContent=fmt(summary.soil_observation_count);
    $("#planCountValue").textContent=fmt(summary.irrigation_plan_count);
    $("#waterRecordedValue").textContent=fmt((Number(summary.recorded_irrigation_volume_liters)||0)/1000);
    const live=Boolean(state.connected&&state.activeFarmId);
    $("#historySourceBadge").textContent=live?t("accountDataBadge"):t("selectFarm");
    $("#historySourceLabel").textContent=live?t("historyFromApi"):t("awaitingFarm");
    const items=[
      ...state.irrigationEvents.map(x=>({kind:"irrigation",date:x.occurred_at,title:t("irrigationEventTitle"),description:[x.method,x.net_depth_mm!=null?x.net_depth_mm+" mm net":null,x.volume_liters!=null?fmt(x.volume_liters)+" L":null,x.duration_minutes!=null?fmt(x.duration_minutes)+" min":null].filter(Boolean).join(" · ")||x.notes||"—",status:isFa()?"ثبت شده":"RECORDED"})),
      ...state.observations.map(x=>({kind:"soil",date:x.observed_at,title:t("soilObservationTitle"),description:[x.theta_vwc!=null?"VWC "+x.theta_vwc:null,x.depletion_mm!=null?x.depletion_mm+" mm depletion":null,x.ec_ds_m!=null?"EC "+x.ec_ds_m+" dS/m ("+(x.ec_basis||"?")+")":null,x.measurement_depth_cm!=null?x.measurement_depth_cm+" cm":null].filter(Boolean).join(" · ")||x.notes||"—",status:isFa()?"ثبت شده":"RECORDED"})),
      ...state.irrigationPlans.map(x=>({kind:"plan",date:x.created_at||x.start_date,title:t("irrigationPlanTitle"),description:(x.start_date||"")+" → "+(x.end_date||"")+" · "+(x.status||"proposed"),status:x.status||"proposed"}))
    ].sort((a,b)=>new Date(b.date||0)-new Date(a.date||0)).slice(0,30);
    const timeline=$("#historyTimeline");
    if(!live||!items.length){
      timeline.className="timeline empty-state";
      timeline.textContent=!live?t("signInSelectFarm"):t("noFarmHistory");
      return;
    }
    timeline.className="timeline";
    timeline.innerHTML=items.map(x=>{
      const mark=x.kind==="irrigation"?"mark-green":x.kind==="soil"?"mark-blue":"mark-amber";
      return '<div class="timeline-item"><span class="timeline-mark '+mark+'"></span><div><strong>'+escapeHtml(x.title)+'</strong><p>'+escapeHtml(x.description)+'</p><small>'+escapeHtml(formatRecordDate(x.date))+'</small></div><span class="timeline-tag">'+escapeHtml(x.status)+'</span></div>';
    }).join("");
  }
  function profilePayload(form) {
    const data = Object.fromEntries(new FormData(form).entries()), profile = {};
    const top = ["name","location_name","latitude","longitude","crop","cultivar"];
    for (const [key,value] of Object.entries(data)) {
      if (top.includes(key) || value === "") continue;
      profile[key] = ["palm_age_years","elevation_m","theta_fc","theta_wp","root_depth_m","depletion_fraction_p","kc","emitter_flow_lph","emitters_per_plant","irrigation_efficiency","planting_density_per_ha","area_ha"].includes(key) ? Number(value) : value;
    }
    return {name:data.name,location_name:data.location_name||null,latitude:data.latitude===""?null:Number(data.latitude),longitude:data.longitude===""?null:Number(data.longitude),crop:data.crop||null,cultivar:data.cultivar||null,profile};
  }
  function updateFarmFeedback(farm, action) {
    const profile=farm?.profile||{}, missing=[];
    if(profile.elevation_m==null)missing.push(isFa()?"ارتفاع محل":"site elevation");
    if(["theta_fc","theta_wp","root_depth_m","depletion_fraction_p"].some(key=>profile[key]==null))missing.push(isFa()?"FC، WP، عمق ریشه و p":"FC, WP, root depth and p");
    if(profile.kc==null||!String(profile.kc_source||"").trim())missing.push(isFa()?"Kc و منبع آن":"Kc and its source");
    if(["area_ha","planting_density_per_ha","emitters_per_plant","emitter_flow_lph"].some(key=>profile[key]==null))missing.push(isFa()?"مساحت، تراکم و مشخصات قطره‌چکان":"area, density and emitter specifications");
    const lead=action==="saved"?(isFa()?"پروفایل ذخیره شد.":"Farm profile saved."):(isFa()?"پروفایل بارگذاری شد.":"Farm profile loaded.");
    const gaps=missing.length?(isFa()?" داده‌های لازم برای محاسبات کامل هنوز ثبت نشده‌اند: ":" Required calculation inputs are still missing: ")+missing.join(isFa()?"، ":", ")+".":"";
    const kcNote=profile.kc!=null?(isFa()?" Kc ثبت‌شده هنوز به‌معنای اعتبارسنجی محلی در بم نیست.":" A saved Kc is not yet locally validated for Bam."):"";
    $("#farmFeedback").textContent=lead+gaps+kcNote;
  }
  async function saveFarm(event) {
    event.preventDefault();
    const payload = profilePayload(event.currentTarget), feedback = $("#farmFeedback");
    if (payload.profile.theta_fc != null && payload.profile.theta_wp != null && payload.profile.theta_wp >= payload.profile.theta_fc) {
      feedback.textContent = isFa() ? "نقطه پژمردگی دائم باید از ظرفیت زراعی کمتر باشد." : "Wilting point must be lower than field capacity."; return;
    }
    try {
      if (state.connected) {
        const path = state.activeFarmId ? "/v1/farms/"+encodeURIComponent(state.activeFarmId) : "/v1/farms";
        const result = await apiRequest(path,{method:state.activeFarmId?"PATCH":"POST",body:JSON.stringify(payload)});
        state.activeFarmId = result.id;state.activeFarm=result;state.lastAssessment=null;store.setItem("vj_farm_id",state.activeFarmId);
        state.observations=[];state.irrigationEvents=[];state.irrigationPlans=[];state.historySummary=null;
        renderObservations();renderHistory();renderOverview();
        const index = state.farms.findIndex(item => item.id === result.id);
        if (index >= 0) state.farms[index] = result; else state.farms.push(result);
        renderFarmSelector();
        $("#farmSelector").value = state.activeFarmId;
        await loadFarmData(state.activeFarmId);
        updateFarmFeedback(result,"saved");
      } else {
        store.setItem("vj_demo_profile",JSON.stringify(payload));
        feedback.textContent = isFa() ? "پروفایل نمونه فقط در این نشست مرورگر ذخیره شد." : "Demo profile saved for this browser session only.";
      }
      toast(feedback.textContent);
    } catch(error) { feedback.textContent = (isFa()?"ذخیره ناموفق: ":"Save failed: ")+error.message; }
  }
  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g,char=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[char]));
  }
  function renderObservations() {
    const list = $("#observationList");
    if (!state.observations.length) {
      list.className="empty-state";
      list.innerHTML="<span>⌁</span><strong>"+t("noObservations")+"</strong><p>"+t("noObservationsText")+"</p>"; return;
    }
    list.className="observation-items";
    list.innerHTML=state.observations.map(item=>{
      const dateText=item.observed_at||item.created_at?.slice(0,10)||"";
      const values=[item.theta_vwc!=null?"VWC "+item.theta_vwc:"",item.depletion_mm!=null?item.depletion_mm+" mm":"",item.ec_ds_m!=null?"EC "+item.ec_ds_m+" dS/m ("+(item.ec_basis||"?")+")":""].filter(Boolean).join(" · ");
      return '<article class="observation-row"><span class="observation-mark">⌁</span><div><strong>'+escapeHtml(dateText)+'</strong><p>'+escapeHtml(values||item.notes||"—")+'</p><small>'+escapeHtml(item.sensor_or_method||"")+'</small></div><span class="timeline-tag">'+(item.demo?(isFa()?"محلی":"LOCAL"):(isFa()?"ثبت شده":"SAVED"))+'</span></article>';
    }).join("");
  }
  async function saveObservation(event) {
    event.preventDefault();
    const form=event.currentTarget,data=Object.fromEntries(new FormData(form).entries());
    if(data.ec_ds_m&&!data.ec_basis){$("#observationFeedback").textContent=isFa()?"برای مقدار EC، مبنای ECe یا ECw را مشخص کنید.":"Select an EC basis when entering an EC value.";return;}
    const payload={};
    for(const [key,value] of Object.entries(data)){if(value==="")continue;payload[key]=["theta_vwc","depletion_mm","ec_ds_m","measurement_depth_cm"].includes(key)?Number(value):value;}
    try{
      if(state.connected){
        if(!state.activeFarmId)throw new Error(isFa()?"ابتدا یک مزرعه در حساب متصل ایجاد کنید.":"Create a farm in the connected account first.");
        await apiRequest("/v1/farms/"+encodeURIComponent(state.activeFarmId)+"/soil-observations",{method:"POST",body:JSON.stringify(payload)});
        await loadFarmData(state.activeFarmId);
        $("#observationFeedback").textContent=isFa()?"مشاهده در حساب شما ذخیره شد.":"Observation saved to your account.";
      }else{
        state.observations.unshift({...payload,created_at:new Date().toISOString(),demo:true});
        store.setItem("vj_observations",JSON.stringify(state.observations));
        $("#observationFeedback").textContent=isFa()?"مشاهده فقط در نشست فعلی ذخیره شد.":"Observation saved for this browser session only.";
        renderObservations();
      }
      form.reset();toast($("#observationFeedback").textContent);
    }catch(error){$("#observationFeedback").textContent=(isFa()?"ذخیره ناموفق: ":"Save failed: ")+error.message;}
  }
  function renderPlanResult(result,source) {
    const irrigate=result.irrigate??result.irrigate_now;
    const net=result.net_irrigation_mm??result.net_refill_mm??0;
    const efficiency=Number($("#planForm").elements.efficiency.value);
    const gross=result.gross_irrigation_mm??net/efficiency;
    const volume=result.gross_volume_liters??gross*Number($("#planForm").elements.area.value);
    const raw=result.raw_mm??Number($("#planForm").elements.taw.value)*Number($("#planForm").elements.p.value);
    const depletion=result.depletion_before_irrigation_mm??result.depletion_mm;
    const fmt=n=>Number(n).toLocaleString(isFa()?"fa-IR":"en-US",{maximumFractionDigits:1});
    const label=source==="api"?(isFa()?"از API":"API"):(isFa()?"محلی / نمونه":"LOCAL DEMO");
    $("#planResult").innerHTML=
      '<span class="result-orb">↗</span><span class="eyebrow">'+(isFa()?"خروجی محاسبه":"CALCULATION OUTPUT")+' · '+label+'</span>'+
      '<h2>'+(irrigate?(isFa()?"آستانه مدل عبور کرده است":"Model threshold reached"):(isFa()?"آستانه مدل هنوز نرسیده است":"Model threshold not reached"))+'</h2>'+
      '<p class="muted">'+(isFa()?"نتیجه قطعی مزرعه نیست؛ ورودی‌ها و فرض‌های مدل را پیش از استفاده بررسی کنید.":"Not a field-validated recommendation. Review all inputs and assumptions before use.")+'</p>'+
      '<div class="result-metrics"><div><span>RAW</span><strong>'+fmt(raw)+' mm</strong></div>'+
      '<div><span>'+(isFa()?"تخلیه پیش از آبیاری":"Pre-irrigation depletion")+'</span><strong>'+fmt(depletion)+' mm</strong></div>'+
      '<div><span>'+(isFa()?"آب خالص مدل":"Modelled net depth")+'</span><strong>'+fmt(net)+' mm</strong></div>'+
      '<div><span>'+(isFa()?"آب ناخالص":"Gross depth")+'</span><strong>'+fmt(gross)+' mm</strong></div>'+
      '<div class="wide"><span>'+(isFa()?"حجم ناخالص معادل":"Equivalent gross volume")+'</span><strong>'+fmt(volume)+' L</strong></div></div>'+
      '<p class="result-caveat">'+(isFa()?"حجم بر مبنای مساحت کل مزرعه است. هندسه خیس‌شدگی قطره‌ای، ظرفیت پمپ، زون‌بندی و محدودیت روزانه سامانه لحاظ نشده‌اند.":"Volume is calculated over the full modelled area. Drip wetting geometry, pump capacity, irrigation zones and daily system limits are not represented.")+'</p>';
  }
  async function fetchDailyWeather(event){
    event.preventDefault();
    const feedback=$("#dailyWeatherFeedback"),button=$("#loadDailyWeather"),day=$("#weatherDay").value;
    if(!state.connected||!state.activeFarmId){feedback.textContent=t("weatherNeedLogin");return;}
    const farm=state.activeFarm;
    if(farm?.latitude==null||farm?.longitude==null){feedback.textContent=t("weatherMissingCoords");return;}
    if(!day||day>localDateISO()){feedback.textContent=isFa()?"تاریخ باید امروز یا گذشته باشد.":"Choose today or an earlier date.";return;}
    button.disabled=true;feedback.textContent=t("weatherLoading");
    try{
      const payload={day};
      const result=await apiRequest("/v1/farms/"+encodeURIComponent(state.activeFarmId)+"/weather-observations",{method:"POST",body:JSON.stringify(payload)});
      const w=result.weather||{},e=result.et0||{};
      const fmt=(value,digits=2)=>Number(value).toLocaleString(isFa()?"fa-IR":"en-US",{maximumFractionDigits:digits});
      const values={weatherEt0:e.et0_mm_day,weatherTmean:w.tmean_c,weatherTmax:w.tmax_c,weatherTmin:w.tmin_c,weatherRain:w.precipitation_mm_day,weatherHumidity:w.relative_humidity_mean_pct,weatherWind:w.wind_speed_2m_m_s,weatherSolar:w.solar_radiation_mj_m2_day,weatherPressure:w.surface_pressure_kpa};
      for(const [id,value] of Object.entries(values))$("#"+id).textContent=value==null?"—":fmt(value);
      $("#weatherResultDate").textContent=result.date;
      $("#weatherWarnings").textContent=t("weatherCaveat")+" "+(result.warnings||[]).join(" ");
      $("#weatherProvenance").textContent=t("weatherRetrieved")+": "+(w.retrieved_at||"—")+" · "+(result.provenance?.latitude??"—")+", "+(result.provenance?.longitude??"—");
      state.lastAssessment={date:result.date,weather:w,et0:e};
      renderOverview();
      $("#dailyWeatherResult").hidden=true;$("#weatherDataPanel").hidden=false;
      feedback.textContent=t("weatherSuccess");
    }catch(error){feedback.textContent=t("weatherError")+error.message;}
    finally{button.disabled=false;}
  }
  async function fetchWeatherAssessment(){
    const feedback=$("#weatherFeedback"),button=$("#fetchWeatherAssessment"),form=$("#planForm");
    if(!state.connected||!state.activeFarmId){feedback.textContent=t("weatherNeedsFarm");return;}
    const profile=state.activeFarm?.profile||{};
    if(profile.kc==null||!String(profile.kc_source||"").trim()){feedback.textContent=t("weatherNeedsKc");return;}
    const weatherDay=form.elements.weatherDay.value||localDateISO(-2);
    if(weatherDay>localDateISO()){feedback.textContent=isFa()?"تاریخ داده تاریخی باید امروز یا گذشته باشد.":"Historical weather date cannot be in the future.";return;}
    const payload={day:weatherDay,kc:Number(profile.kc),kc_source:String(profile.kc_source).trim()};
    const soilReady=["theta_fc","theta_wp","root_depth_m","depletion_fraction_p"].every(key=>profile[key]!=null);
    if(form.elements.depletion.value!==""&&soilReady)payload.depletion_mm=Number(form.elements.depletion.value);
    button.disabled=true;feedback.textContent=t("fetchingWeather");
    try{
      const result=await apiRequest("/v1/farms/"+encodeURIComponent(state.activeFarmId)+"/daily-assessment",{method:"POST",body:JSON.stringify(payload)});
      state.lastAssessment=result;renderOverview();
      const etc=Number(result.etc?.etc_mm_day),rain=Number(result.weather?.precipitation_mm_day),et0=Number(result.et0?.et0_mm_day);
      if(!Number.isFinite(etc)||!Number.isFinite(et0))throw new Error("ET0/ETc was missing from the assessment response.");
      const warning=(result.warnings||[]).slice(0,2).join(" ");
      const fmt=n=>Number(n).toLocaleString(isFa()?"fa-IR":"en-US",{maximumFractionDigits:2});
      const irrigationNote=result.irrigation?(result.irrigation.irrigate_now?t("thresholdReached"):t("belowThreshold")):"";
      feedback.textContent=t("weatherLoaded")+" "+weatherDay+" · ET₀: "+fmt(et0)+" mm/day · ETc: "+fmt(etc)+" mm/day · P: "+(Number.isFinite(rain)?fmt(rain):"—")+" mm. "+irrigationNote+" "+t("weatherSource")+" "+warning;
    }catch(error){feedback.textContent=t("weatherFailed")+error.message;}
    finally{button.disabled=false;}
  }
  async function calculatePlan(event) {
    event.preventDefault();
    const form=event.currentTarget,d=Object.fromEntries(new FormData(form).entries()),v={};
    for(const [key,value] of Object.entries(d))v[key]=value===""?0:Number(value);
    const required=["depletion","etc","rain","area","efficiency","rainFraction","taw","p"];
    if(required.some(key=>d[key]==="")){$("#planFeedback").textContent=isFa()?"همه ورودی‌های محاسبه، از جمله ETc و بارش، باید با داده معتبر تکمیل شوند.":"Complete every required input, including ETc and rainfall, using valid data.";return;}
    if(v.depletion>v.taw){$("#planFeedback").textContent=isFa()?"تخلیه اولیه نمی‌تواند از TAW بیشتر باشد.":"Initial depletion cannot exceed TAW.";return;}
    if(v.efficiency<=0||v.efficiency>1||v.rainFraction<0||v.rainFraction>1||v.p<=0||v.p>1){$("#planFeedback").textContent=isFa()?"مقادیر راندمان، بارش مؤثر یا p خارج از محدوده‌اند.":"Efficiency, effective rainfall fraction or p is out of range.";return;}
    const raw=v.taw*v.p;
    const depletionBefore=Math.min(v.taw,Math.max(0,v.depletion+v.etc-v.rain*v.rainFraction));
    const irrigate=depletionBefore>0&&depletionBefore>=Math.max(0,raw-v.margin);
    const net=irrigate?depletionBefore:0,gross=net/v.efficiency,volume=gross*v.area;
    const demo={raw_mm:raw,depletion_before_irrigation_mm:depletionBefore,irrigate,net_irrigation_mm:net,gross_irrigation_mm:gross,gross_volume_liters:volume};
    try{
      if(state.connected){
        if(!state.activeFarmId)throw new Error(isFa()?"ابتدا یک مزرعه متصل ایجاد کنید.":"Create a farm in the connected account first.");
        const payload={start_date:d.start,initial_depletion_mm:v.depletion,taw_mm:v.taw,depletion_fraction_p:v.p,farm_area_m2:v.area,application_efficiency:v.efficiency,effective_rainfall_fraction:v.rainFraction,safety_margin_mm:v.margin,days:[{day:d.start,etc_mm:v.etc,rainfall_mm:v.rain,source:"user_supplied"}],assumptions:{data_mode:"user_supplied",ui_preview:true}};
        const profile=state.activeFarm?.profile||{},areaHa=Number(profile.area_ha)||0,density=Number(profile.planting_density_per_ha)||0,emittersPerPlant=Number(profile.emitters_per_plant)||0,emitterFlow=Number(profile.emitter_flow_lph)||0;
        if(areaHa>0&&density>0&&emittersPerPlant>0&&emitterFlow>0){payload.emitter_count=Math.round(areaHa*density*emittersPerPlant);payload.emitter_flow_lph=emitterFlow;}
        const saved=await apiRequest("/v1/farms/"+encodeURIComponent(state.activeFarmId)+"/irrigation-plans",{method:"POST",body:JSON.stringify(payload)});
        renderPlanResult(saved.results.days[0],"api");
        await loadFarmData(state.activeFarmId);
        $("#planFeedback").textContent=isFa()?"برنامه در حساب شما ذخیره شد.":"Plan saved to your account.";
      }else{
        renderPlanResult(demo,"demo");
        $("#planFeedback").textContent=isFa()?"محاسبه محلی نمونه انجام شد؛ چیزی به سرور ارسال نشده است.":"Local demo calculation complete; nothing was sent to a server.";
      }
    }catch(error){$("#planFeedback").textContent=(isFa()?"محاسبه/ذخیره ناموفق: ":"Calculation/save failed: ")+error.message;}
  }
  async function saveIrrigationEvent(event){
    event.preventDefault();
    const form=event.currentTarget,feedback=$("#irrigationEventFeedback");
    if(!state.connected||!state.activeFarmId){feedback.textContent=isFa()?"ابتدا وارد حساب شوید و یک مزرعه انتخاب کنید.":"Sign in and select a farm first.";return;}
    const raw=Object.fromEntries(new FormData(form).entries()),payload={};
    const measures=["net_depth_mm","gross_depth_mm","volume_liters","duration_minutes"];
    if(!measures.some(key=>raw[key]!=="")){feedback.textContent=isFa()?"حداقل یکی از مقادیر عمق، حجم یا مدت آبیاری را وارد کنید.":"Enter at least one depth, volume or duration measurement.";return;}
    for(const [key,value] of Object.entries(raw)){if(value==="")continue;payload[key]=measures.includes(key)?Number(value):value;}
    feedback.textContent=t("savingEvent");
    try{
      await apiRequest("/v1/farms/"+encodeURIComponent(state.activeFarmId)+"/irrigation-events",{method:"POST",body:JSON.stringify(payload)});
      await loadFarmData(state.activeFarmId);form.reset();form.elements.occurred_at.value=new Date().toISOString().slice(0,10);
      feedback.textContent=t("eventSaved");
    }catch(error){feedback.textContent=t("saveFailed")+error.message;}
  }
  const answers={
    etc:{
      fa:"ETc نیاز آبی جوی گیاه در شرایط مزرعه است و در روش ضریب گیاهی از رابطه ETc = Kc × ET₀ به‌دست می‌آید. ET₀ از هواشناسی و روش FAO‑56 برآورد می‌شود؛ Kc باید با مرحله رشد و شرایط محلی سازگار باشد.",
      en:"ETc is crop evapotranspiration under field conditions. In the single crop-coefficient approach, ETc = Kc × ET₀. ET₀ is estimated from weather using FAO‑56; Kc must match local conditions and growth stage."
    },
    raw:{
      fa:"RAW آب قابل استفاده‌ای است که پیش از بروز تنش آبی قابل برداشت فرض می‌شود: RAW = p × TAW. در نمونه فعلی TAW=150 و p=0.40، بنابراین RAW=60 میلی‌متر است. این p باید برای محصول، اقلیم و مرحله رشد توجیه شود.",
      en:"RAW is the fraction of total available water that can be depleted before stress is expected: RAW = p × TAW. In this example TAW=150 and p=0.40, so RAW=60 mm. The p value must be justified for crop, climate and growth stage."
    },
    data:{
      fa:"برای ارزیابی بهتر به این داده‌ها نیاز داریم: FC و WP اندازه‌گیری‌شده، عمق مؤثر ریشه، ضریب p مستند، Kc و منبع آن، ارتفاع محل، رطوبت یا تخلیه فعلی خاک همراه با عمق و روش، مساحت و مشخصات واقعی قطره‌چکان‌ها.",
      en:"A defensible assessment needs measured FC and WP, effective root depth, a documented p value, Kc and its source, site elevation, current soil moisture/depletion with depth and method, farm area, and actual emitter specifications."
    }
  };
  function addChat(message,user=false){
    const thread=$("#chatThread"),item=document.createElement("div");
    item.className="chat-message "+(user?"user-message":"assistant-message");
    const avatar=document.createElement("span");avatar.className="chat-avatar";avatar.textContent=user?(isFa()?"ش":"Y"):"V";
    const content=document.createElement("div"),p=document.createElement("p");p.textContent=message;content.appendChild(p);
    if(!user){const small=document.createElement("small");small.textContent=isFa()?"پاسخ آموزشی · بررسی منبع و داده لازم است":"Educational response · source and input validation required";content.appendChild(small);}
    item.append(avatar,content);thread.appendChild(item);thread.scrollTop=thread.scrollHeight;
  }
  async function sendChat(message){
    const text=message.trim();if(!text)return;addChat(text,true);$("#chatInput").value="";
    try{
      if(state.connected&&state.activeFarmId){
        const result=await apiRequest("/v1/chat",{method:"POST",body:JSON.stringify({farm_id:state.activeFarmId,message:text,language:state.locale})});
        addChat(result.message||(isFa()?"پاسخی دریافت نشد.":"No response received."));
      }else{
        const normalized=text.toLowerCase();
        const key=/etc|تبخیر|نیاز آبی|crop evapotranspiration/.test(normalized)?"etc":/raw|آستانه|تخلیه مجاز/.test(normalized)?"raw":/داده|اطلاعات|missing|input/.test(normalized)?"data":null;
        addChat(key?answers[key][state.locale]:(isFa()?"برای پاسخ دقیق‌تر، موضوع را مشخص کنید. می‌توانم ETc، رابطه TAW و RAW و داده‌های موردنیاز را توضیح بدهم. در حالت نمایشی محاسبه‌ای به‌عنوان داده واقعی تولید نمی‌کنم.":"Please specify the topic. I can explain ETc, TAW/RAW and required inputs. In demo mode I will not invent field measurements."));
      }
    }catch(error){addChat((isFa()?"خطای اتصال: ":"Connection error: ")+error.message);}
  }
  function closeMobileMenu(){$("#sidebar").classList.remove("open");$("#mobileScrim").classList.remove("show");$("#menuToggle").setAttribute("aria-expanded","false");}
  function openMobileMenu(){$("#sidebar").classList.add("open");$("#mobileScrim").classList.add("show");$("#menuToggle").setAttribute("aria-expanded","true");}

  document.addEventListener("click",event=>{
    const page=event.target.closest("[data-page]");if(page)navigate(page.dataset.page);
    if(event.target.closest("[data-close-modal]"))closeSettings();
  });
  $("#languageToggle").addEventListener("click",()=>{state.locale=isFa()?"en":"fa";applyLocale();renderObservations();});
  $("#openSettings").addEventListener("click",openSettings);
  $("#connectFromNotice").addEventListener("click",openSettings);
  $("#settingsModal").addEventListener("click",event=>{if(event.target===$("#settingsModal"))closeSettings();});
  document.addEventListener("keydown",event=>{
    if ($("#settingsModal").hidden) return;
    if (event.key === "Escape") { closeSettings(); return; }
    if (event.key === "Tab") {
      const focusable = $("button:not([disabled]),input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[href]", $("#settingsModal")).filter(el => el.offsetParent !== null);
      if (!focusable.length) return;
      const first = focusable[0], last = focusable[focusable.length - 1];
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
      else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
    }
  });
  $("#settingsForm").addEventListener("submit",event=>{event.preventDefault();signIn();});
  $("#signUpButton").addEventListener("click",signUp);
  $("#disconnectApi").addEventListener("click",disconnectApi);
  $("#farmForm").addEventListener("submit",saveFarm);
  $("#farmSelector").addEventListener("change",event => loadFarm(event.target.value));
  $("#observationForm").addEventListener("submit",saveObservation);
  $("#irrigationEventForm").addEventListener("submit",saveIrrigationEvent);
  $("#fetchWeatherAssessment").addEventListener("click",fetchWeatherAssessment);
  $("#weatherForm").addEventListener("submit",fetchDailyWeather);
  $("#weatherDay").value=localDateISO(-3);
  $("#weatherDay").max=localDateISO();
  $("#planForm").addEventListener("submit",calculatePlan);
  $("#focusObservation").addEventListener("click",()=>$("#observationForm").elements.observed_at.focus());
  $("#chatForm").addEventListener("submit",event=>{event.preventDefault();sendChat($("#chatInput").value);});
  $$(".quick-prompts button").forEach(button=>button.addEventListener("click",()=>{
    const key=button.dataset.prompt;sendChat(key==="etc"?"ETc چیست؟":key==="raw"?"آستانه RAW را توضیح بده":"چه داده‌هایی کم است؟");
  }));
  $("#menuToggle").addEventListener("click",()=>$("#sidebar").classList.contains("open")?closeMobileMenu():openMobileMenu());
  $("#mobileScrim").addEventListener("click",closeMobileMenu);

  applyLocale();renderObservations();setConnectionState(false);
  handleAuthCallback();
  if(state.token){
    connectWithSession().catch(async()=>{
      if(await refreshAuthSession()) connectWithSession().catch(()=>setConnectionState(false));
      else setConnectionState(false);
    });
  }
})();