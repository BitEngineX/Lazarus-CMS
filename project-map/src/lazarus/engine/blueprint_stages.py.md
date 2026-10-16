# مستند کامل فایل `src/lazarus/engine/blueprint_stages.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · تاریخ 2026-10-16

## ۱) شناسنامه

| مورد | مقدار |
|---|---|
| مسیر نسبی | `src/lazarus/engine/blueprint_stages.py` |
| تعداد خطوط واقعی | ۱۸۶۳ |
| نوع فایل | Python — ماژول stageهای موتور Blueprint |
| جایگاه در پکیج | یکی از ۴ ماژول حاصل از تجزیهٔ T7.1 (`blueprint_store`/`blueprint_units`/`blueprint_stages`/`blueprint_validate` + فاساد `blueprint_engine.py`) — مالکیت Agent B |
| خلاصهٔ یک‌خطی نقش | ۹ جفت `build_X`/`_apply_X` stateless استاندارد (هر `build_X` یک پرامپت می‌سازد، یک بار مدل را صدا می‌زند، پاسخ پارس‌شده برمی‌گرداند؛ `_apply_X` آن را در دادهٔ blueprint می‌پیچد) + کل موتور قاعده‌محور Fast Mode (نقشهٔ تک‌کالی quick + کاتالوگ ۱۰ قالب + انبساط قطعی `apply_quick_map` با دفتر degrade) |

## ۲) جایگاه در معماری

این فایل قلب مرحلهٔ Blueprint در پایپ‌لاین chat→Proposal→Blueprint→ISA→ASM→executor است. طبق docstring خطوط ۱–۸: هر `build_X` «یک پرامپت از جعبه‌ابزار مشترک و پرس‌وجوهای store می‌سازد، مدل را یک بار صدا می‌زند و پاسخ پارس‌شده برمی‌گرداند؛ هر `_apply_X` پاسخ معتبر را در دادهٔ blueprint می‌پیچد. بدون نخ، بدون checkpoint، بدون I/O» — یعنی هیچ‌کدام تصمیم نمی‌گیرند کی اجرا شوند؛ آن را `blueprint_engine` (orchestrator) و `blueprint_units` (درایور واحد) تعیین می‌کنند. بخش دوم فایل (خط ۱۰۹۴ به بعد) ستون فقری Fast Mode است: `build_quick_map` کل طراحی را در «۱ کال (حداکثر ۳ در حالت شکست API)» می‌گیرد (کامنت خط ۱۰۹۷: «Standard spends 40-90 calls walking nine stages over ~30 units») و `apply_quick_map` بدون هیچ کال دیگری، خروجی را به blueprint کاملی از همان schema استاندارد انبساط می‌دهد («so the compiler and the assembler cannot tell a quick run happened»). صدا زننده‌ها: `blueprint_engine`/`blueprint_units` (استاندارد) و `blueprint_runner.quick_blueprint` (سریع). مالکیت: Agent B (ناحیهٔ blueprint)؛ در تاریخچه: بخش quick محصول کارت FB (M1، 5.13.0) و چهار بیت progress آن مبنای 5.13.2 شد.

## ۳) وابستگی‌ها (import ها)

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `json` (خط ۱۳) | stdlib | سریال‌سازی brief در پرامپت‌های `build_context`/`build_quick_map` |
| `re` (خط ۱۴) | stdlib | `re.findall(r"[A-Za-z0-9]+", ...)` در `_snake` |
| `AIError` (خط ۱۶) | `.lib` | استثنای استاندارد برای هر خروجی نامعتبر/فاقد حداقل‌ها |
| `ask_json` (خط ۱۶) | `.lib` | تنها نقطهٔ تماس با مدل: پرامپت + سیستم + `want="object"` + temperature + `max_tokens` (+ `attempts=1` در quick) |
| `iter_items` (خط ۱۷) | `.proposal_engine` | پیمایش بخش/آیتم‌های proposal برای `_proposal_digest` |
| `class_by_id` (خط ۱۸) | `.blueprint_store` | یافتن یک کلاس در `build_class_detail`/`build_methods` و applyها |
| `classes_of` (خط ۱۸) | `.blueprint_store` | رسترو کلاس‌ها در `_apply_inventory` و `build_api` |
| `entity_classes` (خط ۱۸) | `.blueprint_store` | فهرست کلاس‌های entity برای resolve FK در `build_tables` |
| `_TYPE_RULE` (خط ۱۹) | `.blueprint_units` | قانون متنوع تایپ برای پرامپت کلاس/متد/endpoint |
| `_as_list` (خط ۱۹) | `.blueprint_units` | نرمال‌سازی هر ورودی مدل به لیست امن |
| `_architecture_block` (خط ۱۹) | `.blueprint_units` | بلوک متنی معماری در پرامپت‌های stage 3+ |
| `_class_roster` (خط ۱۹) | `.blueprint_units` | فهرست کلاس‌ها با سقف در پرامپت‌ها |
| `_clean` (خط ۲۰) | `.blueprint_units` | برش/پاک‌سازی رشته با سقف طول |
| `_context_block` (خط ۲۰) | `.blueprint_units` | بلوک متنی design context در پرامپت‌های stage 2+ |
| `_enum_roster` (خط ۲۰) | `.blueprint_units` | فهرست enumها در پرامپت‌ها |
| `_ident` (خط ۲۰) | `.blueprint_units` | نرمال‌سازی شناسه (PascalCase/camelCase) |
| `_method_roster` (خط ۲۱) | `.blueprint_units` | فهرست `Class.method`های موجود — تنها مجازِ `calls` |
| `_notes_block` (خط ۲۱) | `.blueprint_units` | افزودن یادداشت‌های user-loop به پرامپت |
| `_str_list` (خط ۲۱) | `.blueprint_units` | نرمال‌سازی لیست رشته با سقف طول عضو |

نکتهٔ معماری: همهٔ helperهای برادر با پیشوند `_` (خصوصی) از `blueprint_units` import شده‌اند — همان نکتهٔ قرارداد خصوصی بودن که تسک T7.3 آن را «پایان import خصوصی» می‌خواست؛ درون یک پکیج بعد از تجزیه قابل‌دفاع است ولی coupling ساختاری به نام‌های خصوصی برادر باقی است.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر (شمارهٔ خط) |
|---|---|---|---|
| `_SYSTEM` | str | «senior software architect … Reply with one JSON object only … first character { and last } … All text you write is English.» | پیام سیستمی همهٔ کال‌های این فایل (۲۶–۳۲) |
| `_TOKENS` | dict | context 5000، architecture 5000، inventory 4000، class 5000، methods 8000، tables 8000، ui 6000، api 6000، usecases 6000 | سقف token هر stage استاندارد؛ کامنت ۳۵–۳۸ دلیل سقف‌های بالا: مدل رایگان قبل از جواب متن استدلال می‌سازد و «A ceiling that only fits the answer produces a reply truncated mid-object … costs three requests … Tokens are cheap here; calls are not» (۳۹–۴۹) |
| `_CONTEXT_SHAPE` | str (JSON نمونه) | project_name/project_type/one_liner/stack{frontend,backend,database,hosting}/actors[]/capabilities[]/entity_hints/page_hints/integrations/nfr{...}/out_of_scope | اسکلت پاسخ stage 1 (۵۷–۶۹) |
| `_ARCH_SHAPE` | str | style/layers[{id,name,responsibility,depends_on}]/modules[{id,name,responsibility,layer_span,depends_on}] | اسکلت پاسخ stage 2 (۱۶۷–۱۷۱) |
| `_INVENTORY_SHAPE` | str | classes[{name,stereotype,layer,purpose}]/enums[{name,description,values[]}] | اسکلت پاسخ stage 3 (۲۳۹–۲۴۲) |
| `_STEREOTYPES` | set[str] | entity، service، repository، controller، dto، value_object، util | تنها stereotypeهای مجاز؛ خارج از مجموعه → «service» (۲۴۵–۲۴۷) |
| `_CLASS_SHAPE` | str | extends/implements/attributes[{name,type,visibility,description,nullable,default,constraints}]/relationships[{kind,target,multiplicity,description}]/methods[{name,summary}] | اسکلت پاسخ stage 4 (۳۶۶–۳۷۲) |
| `_VISIBILITY` | set[str] | public، private، protected، internal | سطوح دید مجاز؛ خارج → private در attribute و public در متد (۳۷۵) |
| `_REL_KINDS` | set[str] | association، aggregation، composition، dependency، inheritance | انواع رابطهٔ مجاز؛ خارج → association (۳۷۷) |
| `_METHOD_SHAPE` | str | methods[{name,visibility,is_static,description,inputs[{name,type,description,required,default}],output{type,description},raises[{type,when}],preconditions,postconditions,side_effects,calls}] | اسکلت پاسخ stage 5 (۵۱۹–۵۳۳) |
| `_TABLE_SHAPE` | str | tables[{name,maps_to_class,description,columns[{name,sql_type,nullable,primary_key,unique,default,description}],foreign_keys[{column,references,on_delete}],indexes[{name,columns,unique}],validations}] | اسکلت پاسخ stage 6 (۶۶۹–۶۷۹) |
| `_UI_SHAPE` | str | screens[{id,name,route,actor,purpose,components,calls}] | اسکلت پاسخ stage 7-UI (۸۱۲–۸۱۴) |
| `_API_SHAPE` | str | endpoints[{id,method,path,purpose,auth,handler,request{fields},response{type,description},status_codes[{code,when}]}] | اسکلت پاسخ stage 7-API (۸۱۷–۸۲۹) |
| `_HTTP_METHODS` | set[str] | GET، POST، PUT، PATCH، DELETE | متدهای HTTP مجاز endpoint؛ خارج → ردّ کل endpoint (۸۳۲) |
| `_USECASE_SHAPE` | str | use_cases[{id,capability,name,actor,trigger,preconditions,main_flow[{step,by,action,calls}],alternate_flows[{condition,steps}],postconditions}] | اسکلت پاسخ stage 8 (۹۸۰–۹۹۲) |
| `QUICK_MAX_PAGES` | int | 12 | سقف صفحهٔ quick — هم قید پرامپت، هم برش در `_quick_pages`/`apply_quick_map` (۱۱۰۵) |
| `QUICK_MAX_ENTITIES` | int | 6 | سقف entityهای quick (۱۱۰۷) |
| `QUICK_MAX_ATTRIBUTES` | int | 12 | سقف attribute هر entity quick (۱۱۰۹) |
| `QUICK_MAX_CAPABILITIES` | int | 12 | سقف capability quick (۱۱۱۱) |
| `_QUICK_TOKENS` | int | 12000 | سقف token کال بزرگ quick؛ کامنت ۱۱۱۳–۱۱۱۵: «بزرگ‌تر از هر stage استاندارد چون کل طراحی را حمل می‌کند، ولی بسیار زیر ظرفیت یک‌پارچهٔ مدل استدلال‌گر» (۱۱۱۶) |
| `_QUICK_SHAPE` | str | project_name/one_liner/actors[{id,name}]/capabilities[str]/entities[{name,attributes[{name,type,description}],relations[{target,kind}]}]/pages[{template,name,route,purpose,entity,actions}] | اسکلت نقشهٔ quick (۱۱۱۸–۱۱۲۵) |
| `PAGE_TEMPLATES` | tuple[dict] | ۱۰ قالب: home (/, hero+highlights+CTA, HeroSection/FeatureGrid/CtaBanner)، list (/items, toolbar+grid+pagination)، detail (/items/:id)، form (/new)، auth (/login)، dashboard (/dashboard)، profile (/profile)، settings (/settings)، contact (/contact)، error (404) | «کاتالوگ قالبی که داخل wheel شپ می‌شود» — مدل فقط از این idها صفحه می‌سازد؛ قالب ناشناخته → نزدیک‌ترین جایگزین (همیشه قالب اول) + رکورد degraded (۱۱۲۸–۱۱۹۴) |
| `_TEMPLATE_IDS` | set[str] | idهای ۱۰ قالب | تست عضویت سریع در `_quick_pages` (۱۱۹۶) |
| `_QUICK_SQL` | dict | string/str/text/uuid→TEXT؛ int/integer/long→INTEGER؛ bool/boolean→INTEGER؛ float/double/decimal/number→REAL؛ datetime/date/time/json→TEXT؛ bytes→BLOB | نگاشت تایپ quick به SQL (SQLite)؛ تایپ ناشناخته → string + رکورد degrade (۱۳۱۶–۱۳۲۳) |
| `_QUICK_ACTIONS` | tuple[str] | list، create، read، update، delete | اکشن‌های مجاز صفحهٔ quick (۱۳۲۵) |
| `_ACTION_SIGNATURE` | dict | list→(GET,/api/{plural})؛ create→(POST,/api/{plural})؛ read→(GET,/api/{plural}/{id})؛ update→(PUT,/api/{plural}/{id})؛ delete→(DELETE,/api/{plural}/{id}) | امضای HTTP هر اکشن (۱۳۲۷–۱۳۳۳) |
| `_ACTION_HANDLER` | dict | list/create/read/update→هم‌نام؛ delete→destroy | نام متد کنترلر برای هر اکشن (۱۳۳۵–۱۳۳۶) |
| `_ACTION_OUTPUT` | dict | list→(list<{E}>،every matching {e} record)؛ create/read/update→({E}،…)؛ delete→(void،nothing) | تایپ/توضیح خروجی هر اکشن با قالب‌بندی {E}/{e} (۱۳۳۸–۱۳۴۴) |

## ۵) کلاس‌ها و توابع

هیچ کلاسی تعریف نشده — فایل کاملاً توابع ماژول-سطح و stateless است (طبق docstring). به ترتیب تعریف:

### بخش استاندارد (Stage 1–8)

**`_proposal_digest(proposal: dict, per_answer: int = 260) -> str` — خط ۷۳**
- ورودی: دیکشنری proposal؛ خروجی: رشتهٔ چندسطری «[section] id: answer[:260]» فقط برای آیتم‌های دارای answer؛ raises: ندارد.
- گام‌ها: (۱) با `iter_items` همهٔ بخش/آیتم‌ها؛ (۲) برش هر answer به `per_answer` نویسه؛ (۳) join با `\n`.
- عوارض: خالص — بدون IO/کال. در quick با `per_answer=160` صدا زده می‌شود (کوتاه‌تر برای صرفهٔ token).

**`build_context(proposal: dict, notes: str = "") -> dict` — خط ۸۳ (Stage 1 — design context)**
- ورودی: proposal + یادداشت‌ها؛ خروجی: دیکشنری design context؛ raises: `AIError` («design context was not a JSON object» خط ۱۰۹؛ «design context contained no capabilities» خط ۱۵۸).
- گام‌ها: (۱) brief = `proposal["project_brief"]` یا `{}`؛ (۲) پرامپت: brief به‌صورت JSON + خلاصهٔ پاسخ‌ها + قواعد (English، capabilities مهم‌ترین فیلد ۱۰–۲۰تایی، entity_hints اسامی مفرد، stack اسلات‌های تک-تکنولوژی، out_of_scope تکرار انصراف‌های کارفرما) + `_notes_block` + شکل JSON؛ (۳) `ask_json(..., temperature=0.25, max_tokens=_TOKENS["context"])`؛ (۴) ساخت context با تمیزکاری: project_name ≤۱۲۰ (fallback `brief["project_name"]` یا «Untitled Project»)، stack فقط دیکشنری معتبر، actors با id fallback `actor{index}`، capabilities با actor نامعتبر → اولین actor یا «user»، رکورد بدون statement حذف؛ (۵) اگر capabilities خالی → AIError.
- عوارض: یک کال API (قدرت: نوع object). نکته: خروجی کاملاً sanitized — هیچ رشتهٔ خام مدل بیرون نمی‌رود.

**`build_architecture(data: dict, notes: str = "") -> dict` — خط ۱۷۵ (Stage 2 — architecture)**
- ورودی: `data` دارای `design_context`؛ خروجی: {style, layers, modules}؛ raises: `AIError` («architecture was not a JSON object» / «architecture had no layers or no modules» خط ۲۳۰).
- گام‌ها: (۱) پرامپت با `_context_block` و قواعد ۳–۵ لایه (id کلمهٔ lowercase)، ۳–۷ ماژول (id با پیشوند `m_`)، بدون cycle، لایهٔ پایین‌تر وابسته به بالاتر نیست، style متناسب با stack؛ (۲) `ask_json` با temp=0.25؛ (۳) لایه‌ها/ماژول‌ها با `_clean` + lowercase + جای‌گزینی فاصله با `_`؛ id خالی → رد؛ (۴) style پیش‌فرض «layered».
- عوارض: یک کال API. صدا زننده (blueprint_engine) باقی دادهٔ context را نگه می‌دارد؛ این تابع خودش `_apply` ندارد (پیچ‌کردن در orchestrator است).

**`build_inventory(data: dict, module: dict, notes: str = "") -> dict` — خط ۲۵۱ (Stage 3 — class inventory، «one call per module»)**
- ورودی: data + یک ماژول؛ خروجی: {classes, enums}؛ raises: `AIError` («inventory was not a JSON object» / «module {id} produced no classes» خط ۳۴۲).
- گام‌ها: (۱) layer_ids از `data["architecture"]["layers"]`؛ (۲) پرامپت: فقط نام/stereotype/purpose — «Do not design them yet»، رسترو کلاس‌های ماژول‌های دیگر (جلوگیری از دوباره‌نامی)، ۳–۸ کلاس PascalCase مفرد، stereotype از `_STEREOTYPES`، layer از layer_ids، قواعد entity/service/repository/controller، enum فقط برای مجموعهٔ بسته؛ (۳) `ask_json` temp=0.3؛ (۴) کلاس‌ها: name=`_ident`، layer نامعتبر → **آخرین لایه** (خط ۳۰۱)، stereotype نامعتبر → «service»، و فیلدهای خالی extends/implements/attributes/relationships/methods تا stageهای بعد پرشان کنند؛ (۵) enumها: مقادیر از dict یا رشته؛ enum بی‌مقدار → رد؛ (۶) بدون کلاس → AIError.
- عوارض: یک کال API به‌ازای هر ماژول (در ~۳–۷ ماژول = ۳–۷ کال).

**`_apply_inventory(data: dict, module: dict, result: dict) -> None` — خط ۳۴۷**
- گام‌ها: کلاس‌های result که id تکراری نداشته باشند به `data["classes"]` اضافه و به `known` افزوده می‌شوند؛ همان برای enumها.
- عوارض: جهش درج place-order در data — idempotent نسبت به دوباره‌نامی. `module` آرگومان پذیرفته ولی **استفاده نمی‌شود** (امضای یکنواخت برای درایور).

**`build_class_detail(data: dict, class_id: str, notes: str = "") -> dict` — خط ۳۸۱ (Stage 4 — class detail، «one call per class»)**
- ورودی: data + id کلاس؛ خروجی: {extends, implements, attributes, relationships, methods}؛ raises: `AIError` («unknown class» ۳۸۴، «not a JSON object» ۴۲۱، «produced no methods» ۴۷۲).
- گام‌ها: (۱) `class_by_id`؛ (۲) پرامپت: `_TYPE_RULE`، attribute نام camelCase و ۳–۱۲تایی برای entity، هر entity یک `id` + createdAt + updatedAt (در صورت ویرایش‌پذیری)، relationships با kind از `_REL_KINDS` و target فقط از رسترو («Leave the list empty rather than inventing one»)، extends فقط با والد واقعی، ۳–۱۰ متد camelCase فعل + متدهای الزامی هر stereotype (repository → findById/save/delete، controller → هندلر هر endpoint)؛ (۳) `ask_json` temp=0.3؛ (۴) attributes با visibility نامعتبر → private، default/type fallback؛ (۵) relationships با kind نامعتبر → association، multiplicity پیش‌فرض «1..1»؛ (۶) methods: dict یا رشتهٔ خام، dedup با seen؛ (۷) بدون متد → AIError.
- عوارض: یک کال API به‌ازای هر کلاس.

**`_apply_class_detail(data: dict, class_id: str, detail: dict) -> None` — خط ۴۸۴**
- docstring خط ۴۸۵–۴۹۱: «Merge detail into a class, preserving method contracts already paid for. On a repair pass this runs a second time. Rebuilding the method list from scratch would throw away every contract stage 5 generated…»
- گام‌ها: (۱) `class_by_id`؛ None → `KeyError` (نه AIError — این apply داخلی است)؛ (۲) existing = نقشهٔ name→method از متدهای فعلی؛ (۳) برای هر stub در detail: اگر متد قبلیِ هم‌نام با `inputs is not None` وجود دارد (یعنی قراردادِ پرداخت‌شده دارد) → همان آبجکت قبلی با summary به‌روزشده حفظ؛ وگرنه کپی stub؛ (۴) extends/implements/attributes/relationships/methods کلاس جایگزین می‌شوند.
- عوارض: جهش data؛ حفظِ هزینهٔ stage 5 در pase تعمیر — قرارداد مهم صرفهٔ بودجه.

**`build_methods(data: dict, class_id: str, batch: list[dict], notes: str = "") -> dict` — خط ۵۳۷ (Stage 5 — method contracts، batched)**
- ورودی: data + class_id + batch متدها؛ خروجی: dict نام→قرارداد کامل؛ raises: `AIError` («unknown class» ۵۴۰، «was not a JSON object» ۵۸۸، «no usable contracts» ۶۴۸).
- گام‌ها: (۱) `wanted` = خطوط «- name: summary»؛ attributes کلاس به‌صورت «- name: type - description» یا "(none)"؛ (۲) پرامپت: «WRITE CONTRACTS FOR EXACTLY THESE METHODS, no others»، رسترو متدهای موجود فقط مجازِ `calls`، output نوع «void» هم توضیح می‌خواهد، pre/postcondition معنای دقیق، side_effects عینی، raises با نام PascalCase پایان‌یافته به Error، «No placeholder wording»؛ (۳) `ask_json` temp=0.3، max_tokens=8000؛ (۴) فقط نام‌های wanted؛ هر قرارداد: id=`Class.name`، visibility نامعتبر → public، inputs پارامتری، output نامعتبر → void، raises فقط dict با type، pre/post/side_effects/calls با `_str_list`؛ (۵) بدون هیچ قرارداد قابل‌استفاده → AIError.
- عوارض: یک کال API به‌ازای هر batch (بچه‌بندی هزینهٔ کال را نسبت به per-method حذف می‌کند).

**`_apply_methods(data: dict, class_id: str, contracts: dict) -> None` — خط ۶۵۳**
- گام‌ها: برای هر متد کلاس به ترتیب؛ اگر قراردادی هم‌نام در contracts هست → summary قدیمی در قرارداد کپی و جایگزینی در همان index (ترتیب متدها حفظ می‌شود).
- عوارض: جهش؛ summary از stage 4 گم نمی‌شود.

**`build_tables(data: dict, batch: list[dict], notes: str = "") -> dict` — خط ۶۸۳ (Stage 6 — physical data model)**
- ورودی: data + batch کلاس‌های entity؛ خروجی: {tables}؛ raises: `AIError` («table batch was not a JSON object» ۷۳۲، «table batch produced no usable tables» ۷۹۴).
- گام‌ها: (۱) database از `design_context.stack.database` یا «PostgreSQL»؛ (۲) توصیف هر کلاس: attributes با nullable/constraints + relationships؛ (۳) پرامپت: اسامی جدول snake_case جمع، تایپ واقعی `{database}`، PK الزامی، FK با پسوند `_id` و references به `table.column` موجود/آتی، on_delete ∈ {CASCADE, RESTRICT, SET NULL}، ایندکس برای فیلتر/join و کلید یونیک کسب‌وکار، validations قواعد سمت-اپ (نه SQL)؛ (۴) `ask_json` temp=0.25؛ (۵) فیلتر: فقط جدولی که `maps_to_class` ∈ batch و نام و ستون دارد؛ (۶) FK/index/validations با نرمال‌سازی؛ on_delete خالی → RESTRICT.
- عوارض: یک کال API به‌ازای هر batch.

**`_apply_tables(data: dict, batch: list[dict], result: dict) -> None` — خط ۷۹۹**
- گام‌ها: جدول‌های قبلی که `maps_to_class`شان در batch است حذف و جدول‌های جدید append می‌شوند (replace per-batch).
- عوارض: جهش؛ رفتار idempotent در pase تعمیر.

**`build_ui(data: dict, notes: str = "") -> dict` — خط ۸۳۶ (Stage 7-UI — screens)**
- ورودی: data؛ خروجی: {screens}؛ raises: `AIError` («ui was not a JSON object» ۸۵۶، «ui produced no screens» ۸۷۴).
- گام‌ها: (۱) actors از design_context (پیش‌فرض «user»)؛ (۲) پرامپت: یک screen برای هر کار متمایز actor، پوشش همهٔ capabilities، هیچ screen از out_of_scope، route مسیر URL واقعی با `/`، components PascalCase ۲–۶تایی، calls «METHOD /path» و خالی برای صفحهٔ ایستا؛ (۳) `ask_json` temp=0.3؛ (۴) فقط screen با نام؛ id fallback `scr{index}`، route پیش‌فرض «/».
- عوارض: یک کال API. `_apply_ui` ندارد — ادغام در orchestrator/quick.

**`build_api(data: dict, module: dict, notes: str = "") -> dict` — خط ۸۷۹ (Stage 7-API — endpoints per module)**
- ورودی: data + ماژول؛ خروجی: {endpoints}؛ raises: `AIError` («api for {module} was not a JSON object» ۹۱۷).
- گام‌ها: (۱) کنترلر/سرویس‌های همان ماژول؛ هندلرها = همهٔ متدهای نام‌دار «Class.method: description»؛ (۲) پرامپت: method از `_HTTP_METHODS`، path با `/api/`، handler «must be exactly one of the methods listed above»، auth ∈ {public, authenticated, admin}، «Always include the failure status codes»، GET بدون request field؛ (۳) `ask_json` temp=0.25؛ (۴) فیلتر: method معتبر + path؛ id fallback `ep_{module}_{index}`؛ fields با `_ident`؛ status_codes فقط code رقم‌دار (خط ۹۴۴: `str(code.get("code","")).isdigit()`)؛ (۵) **اگر هیچ endpointی هم مجاز نباشد خروجی خالی برگردانده می‌شود — AIError ندارد** (برخلاف بقیهٔ buildها).
- عوارض: یک کال API به‌ازای هر ماژول.

**`_apply_api(data: dict, module: dict, result: dict) -> None` — خط ۹۶۸**
- گام‌ها: endpointهای همان ماژول حذف و result append (replace per-module).
- عوارض: جهش؛ idempotent.

**`build_use_cases(data: dict, batch: list[dict], notes: str = "") -> dict` — خط ۹۹۶ (Stage 8 — use cases)**
- ورودی: data + batch capabilityها؛ خروجی: {use_cases}؛ raises: `AIError` («use case batch was not a JSON object» ۱۰۳۱، «use case batch produced nothing usable» ۱۰۸۰).
- گام‌ها: (۱) listed = «- cap (actor): statement»؛ endpoints = «METHOD /path -> handler» یا "(none)"؛ (۲) پرامپت: سبک UML sequence — هر گام سیستمی متدش را نام می‌برد؛ `calls` فقط از رسترو متدها؛ main flow فقط مسیر موفق ۴–۹ گام شماره‌دار؛ alternate_flows شکست‌های واقعی (invalid input، not found، not authorised، external service down)؛ postconditions بر حسب دادهٔ ذخیره‌شده؛ (۳) `ask_json` temp=0.3؛ (۴) هر use case: capability نامعتبر → اولین batch (خط ۱۰۶۸)؛ flow گام‌ها با step ترتیبی 1..n و `by` نامعتبر → «system»؛ گام بی‌action → رد؛ use case بی‌flow → رد.
- عوارض: یک کال API به‌ازای هر batch.

**`_apply_use_cases(data: dict, batch: list[dict], result: dict) -> None` — خط ۱۰۸۵**
- گام‌ها: use caseهایی که capabilityشان در batch است حذف و result append.
- عوارض: جهش؛ idempotent.

### بخش Fast Mode (خط ۱۰۹۴ به بعد)

**`build_quick_map(proposal: dict, notes: str = "") -> dict` — خط ۱۱۹۹**
- docstring: «The one call quick is built on. … Uses `attempts=1`: a parse failure comes back as a plain AIError and the CALLER decides whether the budget allows another try — the map call never retries behind the budget's back.»
- گام‌ها: (۱) catalog = ۱۰ قالب به‌صورت «- id: purpose (sections: …)»؛ (۲) پرامپت: «Design the QUICK version of it in one shot: the smallest site that is genuinely usable»؛ brief JSON + خلاصهٔ پاسخ‌ها (per_answer=160) + کاتالوگ با قید «every page MUST name one of these ids» + قواعد (۱–۱۲ صفحه کاربردی و بدون padding، ۱–۶ entity هرکدام ۲–۱۲ attribute با attribute عنوان‌مانند، ۳–۱۲ capability، هر صفحهٔ entity-دار entity + actions از list/read/create/update/delete، تایپ‌ها فقط primitive)؛ (۳) `ask_json(..., temperature=0.25, max_tokens=_QUICK_TOKENS, attempts=1)`؛ (۴) دیکشنری نبود → AIError؛ **خروجی خام تمیزکاری نمی‌شود** — انبساط وظیفهٔ `apply_quick_map` است.
- عوارض: دقیقاً یک کال API؛ بازگشت AIError با تلاش ۱ — قرارداد کل بودجهٔ quick.

**`default_quick_map(proposal: dict) -> dict` — خط ۱۲۵۱**
- docstring: «The rule-based map for the worst case: the model answered nothing usable within the budget. A generic but honest slice — home, the first entity as list/detail/form — so quick still returns a site.»
- گام‌ها: (۱) name از brief یا «Quick Site»؛ (۲) nouns از `entity_hints` با `_ident`/حذف فاصله، ≤۶، fallback ["Item"]؛ (۳) نقشهٔ کامل: actor user؛ ۳ capability فعل‌محور (`browse {e}s`, `add a {e}`, `view one {e}`)؛ یک entity با title/description؛ ۴ صفحه: home، list، detail، form — هر کدام با route مبتنی بر `_plural_snake(entity)` و actions درست.
- عوارض: بدون کال؛ «generic but honest» — قرارداد سقوط شفاف quick.

**`_plural_snake(name: str) -> str` — خط ۱۲۹۶**
- docstring: «Post -> posts, Category -> categories, Person -> persons.»
- گام‌ها: `_snake` (fallback "items")؛ y بعد از صامت → «ies»؛ پایان s/x/z/ch/sh → «es»؛ وگرنه «s».
- عوارض: خالص؛ جمع‌سازی ساده (persons، هم عمدی مستند شده).

**`_snake(name: str) -> str` — خط ۱۳۰۶**
- docstring: «CamelCase to snake_case; returns "" when nothing usable survives.»
- گام‌ها: `_clean(name, 60)`؛ `re.findall(r"[A-Za-z0-9]+")`؛ بدون قطعه → ""؛ join lowercase با `_`.
- عوارض: خالص.

**`_contract(owner, name, description, inputs, output, calls=None) -> dict` — خط ۱۳۴۷**
- docstring: «A full method contract in exactly the standard stage-5 shape.»
- خروجی: قرارداد با visibility=public، is_static=False، raises/preconditions/postconditions/side_effects خالی، calls یا [].
- عوارض: خالص — قفل سازگاری schema با stage 5.

**`_param(name, type_, description, required=True) -> dict` — خط ۱۳۶۷**
- خروجی: پارامتر استاندارد stage-5 با `name=_ident(name) or "value"`، default=None.
- عوارض: خالص.

**`apply_quick_map(data: dict, quick_map: dict) -> list[str]` — خط ۱۳۷۵ — مهم‌ترین تابع فایل**
- docstring: «Expand a quick map into a complete blueprint, rule-based, no calls. … it writes every section the compiler reads, in the same shapes, from the compact map the model returned. Anything missing, malformed or out of range is filled from the defaults and reported: the returned list of strings is quick's degrade ledger.»
- ورودی: `data` (دارد `source` = brief) + `quick_map` (خروجی مدل یا default)؛ خروجی: لیست رشته‌های degrade (به انگلیسی)؛ raises: ندارد — هر خرابی fill می‌شود.
- گام‌ها به ترتیب کد:
  1. reasons=[]؛ brief = `data.get("source") or {}`؛ project_name (fallback «Quick Project»).
  2. actors/capabilities/entities/pages از چهار `_quick_*` با همان reasons.
  3. `data["design_context"]`: stack ثابت {"frontend": "server-rendered pages"، "backend": "Flask"، "database": "SQLite"}؛ entity_hints/page_hints از خروجی‌ها؛ nfr={}; out_of_scope از map.
  4. `data["architecture"]`: style ثابت «layered monolith»؛ ۳ لایهٔ presentation/application/data با depends_on درست؛ یک ماژول `m_core` با one_liner به‌عنوان responsibility.
  5. برای هر entity: `relations[name] = entry.pop("_relations")`؛ سه کلاس: entity (layer=data، stereotype=entity، attributes از نقشه، purpose fallback)، `XRepository` (متودهای findById/save/list/delete — `_quick_repository`)، `XController` (list/create/read/update/destroy — `_quick_controller`).
  6. روابط: برای هر کلاس entity، فقط relهایی که target در کلاس‌ها هست به `relationships` وصل می‌شود (خط ۱۴۵۴–۱۴۵۶).
  7. جدول‌ها: برای هر entity `_quick_table` با relations و مجموعهٔ نام entityها (فقط entityها جدول دارند؛ «repositories and controllers never do» — کامنت ۱۷۶۳).
  8. endpoints: برای هر entity پنج endpoint با `_quick_endpoints` و plural per-entity (خط ۱۴۶۴–۱۴۶۷).
  9. `data["enums"]=[]`؛ `data["classes"]`، `data["data_model"]={"tables":...}`، `data["api"]={"endpoints":...}`.
  10. **fill صفحهٔ home** (کامنت ۱۴۷۴–۱۴۷۷): اگر هیچ صفحه‌ای هم‌زمان `template=="home"` و `route=="/"` نبود → صفحهٔ home از قالب اول با id `scr_home` (یا `scr_home_2` در صورت تداخل) با `filled: True` درج در index 0 + رکورد degrade «page home filled from the default template» — «A page that merely FELL BACK to the home template … keeps its own route and does not occupy the "/" slot».
  11. screens: `signatures` = (method,path)→endpoint؛ تا `QUICK_MAX_PAGES` صفحه: calls فقط اکشن‌هایی که امضایشان endpoint واقعی پیدا کند (`_action_signature_for`)؛ id fallback `scr{index}`؛ actor fallback؛ خروجی در `data["ui"]`.
  12. use cases: برای هر capability یک uc با یک گام actor و `calls=[first_controller.list]` (اولین کنترلر موجود، وگرنه [])؛ در `data["use_cases"]`.
  13. return reasons.
- عوارض: جهش کامل data؛ **صفر کال API** — کل ارزش بودجهٔ quick همین‌جاست؛ خروجی بایت‌معادل شکل‌های استاندارد تا کامپایلر/اسمبلر تفاوتی نبینند.

**`_action_signature_for(action, entity, plural_by_entity) -> tuple[str, str] | None` — خط ۱۵۳۶**
- docstring: «The (METHOD, path) one page action rides on, when it resolves.»
- گام‌ها: action تمیز/lower؛ خارج از `_ACTION_SIGNATURE` یا entity خالی → None؛ plural از map؛ مسیر `.format(plural=plural)`.
- عوارض: خالص.

**`_quick_actors(quick_map, reasons) -> list[dict]` — خط ۱۵۴۹**
- گام‌ها: ≤۳ actor (برش ۳)؛ id lowercase fallback `actor{index}`؛ name fallback = id؛ بدون هیچ actor → {id:user، name:User، description:the person using the product} + رکورد «actors filled from the default profile».
- عوارض: خالص + append به reasons.

**`_quick_capabilities(quick_map, reasons) -> list[dict]` — خط ۱۵۶۶**
- گام‌ها: ≤`QUICK_MAX_CAPABILITIES` عبارت فعل؛ actor همه «user»؛ id `cap{index}`؛ خالی → «use the product» + «capabilities filled from the default profile».
- عوارض: خالص.

**`_quick_entities(quick_map, reasons) -> list[dict]` — خط ۱۵۸۴**
- گام‌ها: (۱) ≤۶ entity؛ dedup با `known`؛ (۲) attributes ≤۱۲ با dedup؛ **type نامعتبر → «string» + رکورد degrade «attribute {E}.{a} had type "{t}" - recorded as string»** (خط ۱۶۰۴–۱۶۰۹)؛ هر attribute شکل کامل stage-4 (private، nullable=False)؛ (۳) سه anchor اجباری: id/createdAt/updatedAt اگر غایب‌اند درج می‌شوند (id در ابتدای لیست، دو تاریخ در انتها — خط ۱۶۲۰) با توضیح‌های ثابت؛ (۴) relations: kind fallback «composition»، multiplicity ثابت «1..n»، توضیح «the {e} belongs to this record»؛ در `_relations` موقت (کامنت ۱۶۴۱: «consumed by apply_quick_map, not part of the class shape»)؛ (۵) بدون هیچ entity → entity پیش‌فرض «Item» با ۵ attribute (id/title/description/createdAt/updatedAt) + «entities filled from the default profile»؛ کامنت ۱۶۴۶–۱۶۴۸: «a site without records is a brochure, and quick owes the owner a usable product».
- عوارض: خالص.

**`_quick_repository(entity, repo) -> dict` — خط ۱۶۷۶**
- خروجی: کلاس repository با ۴ قرارداد کامل `_contract`: findById(id)→entity؛ save(item)→entity؛ list(query? )→list<entity>؛ delete(id)→void.
- عوارض: خالص؛ «newest first» در توضیح list — وعدهٔ رفتاری که پیاده‌سازی executor باید برساند.

**`_quick_controller(entity, repo, controller) -> dict` — خط ۱۷۰۷**
- خروجی: کلاس controller (layer=presentation) با ۵ قرارداد: list(query?)→list<entity>، calls [repo.list]؛ create(item)→entity، calls [repo.save]؛ read(id)→entity، calls [repo.findById]؛ update(id,item)→entity، calls [repo.findById, repo.save]؛ destroy(id)→void، calls [repo.delete].
- عوارض: خالص؛ calls دقیقاً به متدهای repository اشاره دارند — سازگار با validate «reference resolution».

**`_quick_table(entity, relations, entity_names) -> dict` — خط ۱۷۴۷**
- گام‌ها: (۱) name = `entity["id"]`؛ table = `_plural_snake`؛ (۲) هر attribute → ستون با name snake (`_snake(attribute["name"]) or attribute["name"]`)، sql_type از `_QUICK_SQL` (fallback TEXT)، nullable فقط اگر ستون id/created_at/updated_at نباشد، primary_key و unique فقط id؛ (۳) FK فقط برای rel با target ∈ entity_names («A foreign key only points at a table that exists: entity names get a table in this same loop, repositories and controllers never do» — کامنت ۱۷۶۳–۱۷۶۴) با ستون `{snake(target)}_id`، references `{plural(target)}.id`، on_delete=CASCADE؛ (۴) indexes/validations خالی.
- عوارض: خالص.

**`_quick_endpoints(entity, plural) -> list[dict]` — خط ۱۷۸۳**
- گام‌ها: ۵ spec (list GET /api/{plural} 200، create POST 201، read GET /api/{plural}/{id} 200+404، update PUT 200+404، delete DELETE 200+404)؛ request فقط برای create/update با فیلد item از نوع entity؛ خروجی response از `_ACTION_OUTPUT` با `.format(E=name, e=lower)`؛ handler از `_ACTION_CONTROLLER`… دقیقاً `f"{controller}.{_ACTION_HANDLER[action]}"`؛ auth همه «public»؛ purpose = entity purpose برای هر پنج (یا متن پیش‌فرض per-action)؛ id `ep_{plural}_{action}`.
- عوارض: خالص؛ DELETE با 200 (نه 204) — انتخاب ثابت‌شده.

**`_quick_pages(quick_map, reasons) -> list[dict]` — خط ۱۸۲۳**
- گام‌ها: (۱) صفحات خام تا سقف؛ مازاد → شمارندهٔ dropped؛ (۲) template_id lowercase؛ قالب ناشناخته → قالب اول (home) + رکورد «page "{name}" named template "{t}" - rendered as "{home}"» (۱۸۳۶–۱۸۳۹)؛ (۳) route از raw یا قالب؛ **dedup با پسوند `-2` در حلقهٔ while (۱۸۴۱–۱۸۴۳)**؛ (۴) entity با `_ident`؛ actions فیلترشده به `_QUICK_ACTIONS`؛ (۵) id = `scr_{template}` + پسوند `_{len(pages)+1}` فقط وقتی id پایه تکراری باشد (۱۸۴۹–۱۸۵۰)؛ (۶) dropped>0 → رکورد «N page(s) dropped - the quick cap is 12 pages».
- عوارض: خالص؛ pages خروجی فیلدهای template/entity/actions را نگه می‌دارند (فراتر از شکل `ui.screens`) — مصرف داخلی توسط `apply_quick_map` قبل از تبدیل به screens.

## ۶) پوشش ترتیبی فایل (هیچ بازه‌ای جا نیفتد)

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۹ | docstring ماژول: قرارداد build/apply و بی‌دولتی بودن stageها | قرارداد مرزی با orchestrator/units |
| ۱۰–۱۵ | blank + `__future__` + importهای json/re | استاندارد و ابزار |
| ۱۶–۲۲ | import از lib/proposal_engine/blueprint_store/blueprint_units | تزریق تنها وابستگی‌ها |
| ۲۳–۲۵ | blank×3 | — |
| ۲۶–۳۲ | `_SYSTEM` | سیستمی مشترک همهٔ کال‌ها |
| ۳۳–۳۸ | کامنت توضیح سقف token (استدلال مدل رایگان، هزینهٔ truncation) | مستندسازی تصمیم budget |
| ۳۹–۴۹ | `_TOKENS` (۹ stage) | سقف token per-stage |
| ۵۰–۵۶ | blank + سربرگ Stage 1 | تفکیک بصری |
| ۵۷–۶۹ | `_CONTEXT_SHAPE` | اسکلت خروجی stage 1 |
| ۷۰–۷۲ | blank | — |
| ۷۳–۷۹ | `_proposal_digest` | فشرده‌سازی proposal برای پرامپت |
| ۸۰–۸۲ | blank | — |
| ۸۳–۱۵۹ | `build_context` | stage 1 کامل (پرامپت/کال/سانیتایز/AIError) |
| ۱۶۰–۱۶۲ | blank | — |
| ۱۶۳–۱۶۵ | سربرگ Stage 2 | تفکیک |
| ۱۶۶–۱۷۴ | blank + `_ARCH_SHAPE` | اسکلت stage 2 |
| ۱۷۵–۲۳۱ | `build_architecture` | stage 2 کامل |
| ۲۳۲–۲۳۸ | blank + سربرگ Stage 3 | تفکیک («one call per module») |
| ۲۳۹–۲۴۲ | `_INVENTORY_SHAPE` | اسکلت stage 3 |
| ۲۴۳–۲۵۰ | blank + `_STEREOTYPES` | مجموعهٔ stereotypeهای مجاز |
| ۲۵۱–۳۴۳ | `build_inventory` | stage 3 کامل |
| ۳۴۴–۳۴۶ | blank | — |
| ۳۴۷–۳۵۸ | `_apply_inventory` | ادغام idempotent inventory |
| ۳۵۹–۳۶۴ | blank + سربرگ Stage 4 («one call per class») | تفکیک |
| ۳۶۵–۳۷۹ | blank + `_CLASS_SHAPE` + `_VISIBILITY` + `_REL_KINDS` | ثابت‌های stage 4 |
| ۳۸۱–۴۸۰ | `build_class_detail` | stage 4 کامل |
| ۴۸۱–۴۸۳ | blank | — |
| ۴۸۴–۵۱۱ | `_apply_class_detail` | merge حفظ‌کنندهٔ قراردادهای stage 5 |
| ۵۱۲–۵۱۸ | blank + سربرگ Stage 5 (batched) | تفکیک |
| ۵۱۹–۵۳۶ | blank + `_METHOD_SHAPE` | اسکلت قرارداد متد |
| ۵۳۷–۶۴۹ | `build_methods` | stage 5 کامل (batch) |
| ۶۵۰–۶۵۲ | blank | — |
| ۶۵۳–۶۶۱ | `_apply_methods` | جایگزینی حفظ ترتیب |
| ۶۶۲–۶۷۹ | blank + سربرگ Stage 6 + `_TABLE_SHAPE` | ثابت stage 6 |
| ۶۸۳–۷۹۵ | `build_tables` | stage 6 کامل (batch، FK/index/validations) |
| ۷۹۶–۷۹۸ | blank | — |
| ۷۹۹–۸۰۴ | `_apply_tables` | replace per-batch |
| ۸۰۵–۸۳۳ | blank + سربرگ Stage 7 + `_UI_SHAPE` + `_API_SHAPE` + `_HTTP_METHODS` | ثابت‌های stage 7 |
| ۸۳۶–۸۷۵ | `build_ui` | صفحه‌ها |
| ۸۷۶–۸۷۸ | blank | — |
| ۸۷۹–۹۶۴ | `build_api` | endpointها per module |
| ۹۶۵–۹۶۷ | blank | — |
| ۹۶۸–۹۷۲ | `_apply_api` | replace per-module |
| ۹۷۳–۹۹۲ | blank + سربرگ Stage 8 + `_USECASE_SHAPE` | ثابت stage 8 |
| ۹۹۶–۱۰۸۱ | `build_use_cases` | use caseها به سبک sequence |
| ۱۰۸۲–۱۰۸۴ | blank | — |
| ۱۰۸۵–۱۰۹۰ | `_apply_use_cases` | replace per-capability |
| ۱۰۹۱–۱۱۰۳ | blank + بلوک کامنت Fast Mode | فلسفهٔ quick: ۱ کال (max 3)، پرکردن قاعده‌محور، شکل‌های همان استاندارد |
| ۱۱۰۵–۱۱۱۱ | چهار `QUICK_MAX_*` | سقف‌های quick |
| ۱۱۱۲–۱۱۱۶ | کامنت + `_QUICK_TOKENS=12000` | سقف token کال بزرگ |
| ۱۱۱۸–۱۱۲۵ | `_QUICK_SHAPE` | اسکلت نقشهٔ quick |
| ۱۱۲۷–۱۱۹۴ | کامنت کاتالوگ + `PAGE_TEMPLATES` (۱۰ قالب) | قرارداد صفحهٔ quick در wheel |
| ۱۱۹۶–۱۱۹۷ | `_TEMPLATE_IDS` | مجموعهٔ id قالب |
| ۱۱۹۹–۱۲۴۷ | `build_quick_map` | تک‌کالی quick با attempts=1 |
| ۱۲۵۱–۱۲۸۹ | `default_quick_map` | نقشهٔ قاعده‌محور بدترین حالت |
| ۱۲۹۱–۱۳۰۳ | blank + سربرگ helper + `_plural_snake` | جمع‌سازی |
| ۱۳۰۶–۱۳۱۳ | `_snake` | CamelCase→snake |
| ۱۳۱۶–۱۳۴۴ | `_QUICK_SQL` + `_QUICK_ACTIONS` + `_ACTION_SIGNATURE` + `_ACTION_HANDLER` + `_ACTION_OUTPUT` | جداول نگاشت quick |
| ۱۳۴۷–۱۳۶۹ | `_contract` + `_param` | سازنده‌های قرارداد stage-5-compatible |
| ۱۳۷۲–۱۳۷۴ | سربرگ «the deterministic expansion» | تفکیک |
| ۱۳۷۵–۱۵۳۳ | `apply_quick_map` | انبساط قطعی کامل blueprint + fill home + screens + use cases + دفتر degrade |
| ۱۵۳۶–۱۵۴۶ | `_action_signature_for` | اتصال action صفحه به endpoint |
| ۱۵۴۹–۱۵۶۳ | `_quick_actors` | نرمال‌سازی actorها |
| ۱۵۶۶–۱۵۸۱ | `_quick_capabilities` | نرمال‌سازی capabilityها |
| ۱۵۸۴–۱۶۷۳ | `_quick_entities` | نرمال‌سازی entity/attribute/anchorها + fallback Item |
| ۱۶۷۶–۱۷۰۴ | `_quick_repository` | کلاس repository قاعده‌محور |
| ۱۷۰۷–۱۷۴۴ | `_quick_controller` | کلاس controller قاعده‌محور |
| ۱۷۴۷–۱۷۸۰ | `_quick_table` | جدول SQL قاعده‌محور |
| ۱۷۸۳–۱۸۲۰ | `_quick_endpoints` | ۵ endpoint قاعده‌محور |
| ۱۸۲۳–۱۸۶۳ | `_quick_pages` | نرمال‌سازی صفحه‌ها + dedup route + cap + degrade |

## ۷) بازبینی سخت‌گیرانه

- **خط ۲ — ادعای docstring «nine build/apply stage pairs» دقیق نیست:** در این فایل ۹ تابع `build_*` وجود دارد ولی فقط ۶ `_apply_*` (inventory، class_detail، methods، tables، api، use_cases)؛ `build_context`/`build_architecture`/`build_ui` apply ندارند (ادغام‌شان در `blueprint_engine`/`apply_quick_map` است). docstring گمراه‌کنندهٔ خفیف؛ رفتار درست، سند ناقص.
- **خط ۱۹–۲۲ — import نام‌های خصوصی از برادر:** `_TYPE_RULE`، `_clean`، `_as_list` و … همگی پیشوند `_` دارند و از `blueprint_units` می‌آیند. درون پکیج قابل‌دفاع، ولی دقیقاً همین قرارداد ناقص بود که T7.3 «پایان import خصوصی» را خواست؛ شکستن‌شان (تغییر نام/امضا در units) بی‌سروصدا این فایل را می‌شکند — بدون هیچ تست API جدا. (بدهی ساختاری)
- **خط ۱۸۴۱–۱۸۴۳ — dedup route با پسوند `-2` می‌تواند زنجیره‌ای نگردد:** `while route in routes: route = f"{route}-2"` — اگر `"/x"` و `"/x-2"` هر دو موجود باشند، مسیر سوم `"/x-2-2"` می‌شود نه `"/x-3"`. نادرست نیست (unique می‌ماند) ولی غیرقابل‌پیش‌بینی برای UI و مرتب‌سازی. (minor)
- **خط ۱۴۸۱–۱۴۸۳ — تداخل id در fill صفحهٔ home:** اگر مدل دو صفحهٔ template=home بدهد که هیچ‌کدام روی "/" نیستند، `_quick_pages` idهای `scr_home` و `scr_home_2` می‌سازد؛ سپس fill home در `apply_quick_map` `scr_home_2` دومی را انتخاب می‌کند و **دو صفحه با id یکسان** تولید می‌شود. فقط در این ترکیب لبه‌ای رخ می‌دهد؛ validateهای duplicate در quick (subset بحرانی) ممکن است بگیرندش، اما در همین فایل دفاعی نیست. (باگ لبه‌ای بالقوه)
- **خط ۳۰۱ — layer نامعتبر → `layer_ids[-1]`:** کلاسی که مدل لایهٔ ساختگی داده به‌بی‌صدا در «آخرین لایه» می‌افتد (معمولاً data) — بدون رکورد degrade (برخلاف فلسفهٔ quick). در استاندارد دفتر degrade وجود ندارد، پس سازگار است، ولی انتخاب «آخرین» به‌جای «application» دلخواه است و با ترتیب لایه‌های مدلی که ۵ لایه می‌دهد رفتار متفاوتی دارد. (سلیقه‌ای/بدون ردگیری)
- **خط ۵۴۷–۵۵۴ — `_class_roster(data, 60)` سقف ۶۰ در build_methods اما ۵۰ در build_api:** دو سقف متفاوت برای دو پرامپت مشابه — بدون توضیح؛ احتمالاً بودجهٔ token prompt. فقط اثری بر کیفیت پاسخ؛ سازگارتر بودن اگر هردو یکسان بودند.
- **خط ۹۴۴ — `str(code.get("code","")).isdigit()`:** کد status به `int()` در خط ۹۴۲ کست می‌شود؛ رشتهٔ « ۲۰۱ » با فاصله isdigit نمی‌شود و سقوط می‌کند — ریسک کم و قابل قبول.
- **خط ۱۶۲۰ — درج anchor ها:** `attributes.insert(0 if anchor=="id" else len(attributes), ...)` — یعنی createdAt/updatedAt به ترتیب پایان لیست اضافه می‌شوند؛ درست، ولی اگر مدل «ID» (حروف بزرگ) بدهد `_ident` احتمالاً نرمال می‌کند — وگرنه anchor دوم ایجاد می‌شود (id و ID با هم). رفتار قابل مشاهده ولی نه خطا.
- **خط ۱۷۹۲ — DELETE با کد 200:** کنوانسیون 204 متداول‌تر است؛ در دفترِ خودِ سیستم درست است (status_codes فقط مستند), سازگاری داخلی حفظ شده.
- **خط ۱۴۰۷ — `out_of_scope` در design_context از quick_map خوانده می‌شود اما `_QUICK_SHAPE` فیلد out_of_scope ندارد:** یعنی این فیلد در quick همیشه خالی است مگر مدل خارج از schema بدهد. fill صادقانه، ولی سقف قرارداد پرامپت و فیلد مصرفی ناهم‌خوان‌اند. (ناسازگاری schema کوچک)
- **TODO/FIXME/کد مرده/ریسک امنیتی:** در این فایل یافت نشد؛ هیچ ورودی مدل بدون sanitize استفاده نمی‌شود (همه از `_clean`/`_ident`/`_str_list` می‌گذرند) و SQL تولیدشده فقط دادهٔ طراحی است نه اجرا (اجرای آن سمت executor/قاب جداست).

## ۸) اتصال‌ها

- **چه فایل‌هایی این را import/فراخوانی می‌کنند:** Grep در `src/` و `tests/` برای `blueprint_stages`:
  - `src/lazarus/engine/blueprint_engine.py` (فاساد/ orchestrator) — صدا زدن جفت‌های استاندارد و re-export.
  - `src/lazarus/engine/blueprint_runner.py` — مسیر `quick_blueprint` (`build_quick_map` → `apply_quick_map` یا `default_quick_map`)؛ همین مسیر در 5.13.1 به session وصل شد (فیکس Task 27).
  - `src/lazarus/engine/__init__.py`-محور مصرف‌کنندگان غیرمستقیم: `modules/session.py` (dispatch بر اساس build_depth)، `modules/quickbuild.py` (ناحیهٔ build سریع).
  - تست‌ها: `tests/test_quick_stage_notes.py` (برچسب‌های ۴ بیتی quick)، `tests/test_engine_selftest.py` و selftest داخلی (`engine/test_runner.py`) که prompt rendering و shapes را چک می‌کنند.
- **این فایل چه چیزهایی را فراخوانی می‌کند:** `ask_json` و `AIError` از `engine/lib.py` (نقطهٔ یگانهٔ تماس API)؛ `iter_items` از `proposal_engine`؛ queryهای `blueprint_store` (`class_by_id/classes_of/entity_classes`)؛ helperهای `blueprint_units` (`_clean/_ident/_as_list/_str_list/_context_block/_architecture_block/_class_roster/_enum_roster/_method_roster/_notes_block/_TYPE_RULE`). خروجی‌ها مصرف `compiler_engine` و `assembler` می‌شوند (قرارداد «cannot tell a quick run happened»).

## بسته‌شدن PB-08 (PR #62)

`_quick_capabilities(quick_map, reasons, actors)` به‌جای "user" ثابت به actor اصلیِ نقشه می‌بندد؛ `_check_api_and_flows` هر ارجاع actor روی screenها و use_caseها را به `design_context.actors` resolve می‌کند (`unknown_actor`؛ actor خالی بی‌موضوع این چک است). فیکسچر selftest فهرست actorsای که use_caseهایش همیشه فرض می‌کردند گرفت. پروب‌ها: `tests/test_pb08_actor_binding.py` (۶ پروب).
