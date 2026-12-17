<template>
  <div class="page-shell detail-page">
    <div class="detail-breadcrumb">
      <router-link to="/reviews">
        <el-icon><ArrowLeft /></el-icon>
        审查记录
      </router-link>
      <span>/</span>
      <span>REVIEW #{{ paddedId }}</span>
    </div>

    <div v-if="loading" class="detail-skeleton">
      <el-skeleton animated :rows="2" />
      <div class="detail-skeleton__grid">
        <el-skeleton animated :rows="7" />
        <el-skeleton animated :rows="5" />
      </div>
    </div>

    <div v-else-if="loadError" class="detail-error surface">
      <div class="detail-error__icon"><el-icon><Warning /></el-icon></div>
      <h1>无法打开这份审查记录</h1>
      <p>{{ loadError }}</p>
      <div>
        <el-button @click="$router.push('/reviews')">返回审查记录</el-button>
        <el-button type="primary" @click="fetchReview()">重新加载</el-button>
      </div>
    </div>

    <template v-else-if="review">
      <!-- 审查进行中 -->
      <template v-if="isProcessing">
        <section class="processing-card fade-up">
          <div class="processing-copy">
            <div class="processing-kicker">
              <span class="processing-kicker__pulse" />
              {{ review.status === 'queued' ? 'TASK QUEUED' : 'ANALYSIS IN PROGRESS' }}
            </div>
            <h1>{{ review.status === 'queued' ? '审查任务已排队。' : '正在读懂这份合同。' }}</h1>
            <p class="processing-subtitle">
              {{ review.contract.title }}<br />
              <span>{{ review.contract.original_filename }}</span>
            </p>

            <div class="processing-progress">
              <div class="processing-progress__number">
                <strong>{{ Math.max(review.progress || 0, 3) }}</strong><span>%</span>
              </div>
              <div class="processing-progress__copy">
                <span>当前阶段</span>
                <strong>{{ review.stage || '等待审查' }}</strong>
              </div>
            </div>
            <div class="processing-progress__track">
              <span :style="{ width: `${Math.max(review.progress || 0, 3)}%` }" />
            </div>

            <ol class="processing-steps">
              <li
                v-for="(step, index) in progressSteps"
                :key="step.title"
                :class="{
                  'is-done': index < activeStepIndex,
                  'is-active': index === activeStepIndex,
                }"
              >
                <span class="processing-steps__dot">
                  <el-icon v-if="index < activeStepIndex"><Check /></el-icon>
                  <span v-else>{{ String(index + 1).padStart(2, '0') }}</span>
                </span>
                <div>
                  <strong>{{ step.title }}</strong>
                  <small>{{ step.description }}</small>
                </div>
              </li>
            </ol>

            <p class="processing-note">
              <el-icon><InfoFilled /></el-icon>
              审查在后台进行，可保持本页打开，也可以稍后从审查记录中查看结果。
            </p>
          </div>

          <div class="processing-visual" aria-hidden="true">
            <div class="processing-orbit processing-orbit--one" />
            <div class="processing-orbit processing-orbit--two" />
            <div class="processing-sheet">
              <div class="processing-sheet__head">
                <span>CONTRACT REVIEW</span>
                <i>CI / {{ paddedId }}</i>
              </div>
              <div class="processing-sheet__title" />
              <div class="processing-sheet__line w86" />
              <div class="processing-sheet__line w74" />
              <div class="processing-sheet__clause">
                <div class="processing-sheet__line w92" />
                <div class="processing-sheet__line w68" />
                <span class="processing-sheet__risk">RISK</span>
              </div>
              <div class="processing-sheet__line w80" />
              <div class="processing-sheet__line w52" />
              <div class="processing-sheet__stamp">审</div>
              <span class="processing-scanline" />
            </div>
            <div class="processing-chip processing-chip--a">
              <span class="processing-chip__dot" />
              规则引擎扫描条款
            </div>
            <div class="processing-chip processing-chip--b">
              <span class="processing-chip__spinner" />
              大模型语义研判
            </div>
            <span class="processing-coordinate">SECURE ANALYSIS / {{ review.contract.file_type.toUpperCase() }}</span>
          </div>
        </section>

        <div class="processing-foot">
          <span><el-icon><Lock /></el-icon>文件与结果仅在本账户可见</span>
          <span @click="$router.push('/reviews')">返回审查记录</span>
        </div>
      </template>

      <!-- 审查失败 -->
      <template v-else-if="isFailed">
        <section class="failed-card fade-up">
          <div class="failed-card__visual">
            <div class="failed-seal"><el-icon><Warning /></el-icon></div>
            <span>INTERRUPTED</span>
          </div>
          <div class="failed-card__copy">
            <span class="eyebrow">Review interrupted</span>
            <h1>本次审查未能完成。</h1>
            <p>
              合同文件已保存，但分析过程遇到了问题。可以重新发起审查；
              如果问题持续出现，请检查文件格式或模型接口配置。
            </p>
            <div class="failed-reason">
              <span>失败原因</span>
              <p>{{ review.error_message || '审查服务暂时不可用，请稍后重试。' }}</p>
            </div>
            <div class="failed-actions">
              <button type="button" class="primary-action" :disabled="retrying" @click="retryReview">
                <span v-if="retrying" class="button-spinner" />
                <el-icon v-else><Refresh /></el-icon>
                {{ retrying ? '正在重新发起…' : '重新审查' }}
              </button>
              <button type="button" class="ghost-action" @click="$router.push('/reviews')">返回记录</button>
            </div>
          </div>
        </section>
      </template>

      <!-- 审查完成 -->
      <template v-else>
        <header class="review-header fade-up">
          <div class="review-header__copy">
            <span class="eyebrow">Review completed · #{{ paddedId }}</span>
            <h1>{{ review.contract.title }}</h1>
            <div class="review-header__meta">
              <span>{{ review.contract.original_filename }}</span>
              <i />
              <span>{{ review.contract.file_type.toUpperCase() }}</span>
              <i />
              <span>{{ review.contract.page_count }} 页</span>
              <i />
              <span>{{ formatNumber(review.contract.char_count) }} 字</span>
              <i />
              <span>{{ formatDateTime(review.finished_at) }}</span>
            </div>
          </div>
          <div class="review-header__actions">
            <button type="button" class="outline-action" :disabled="rerunning" @click="rerunReview">
              <el-icon><Refresh /></el-icon>
              再次审查
            </button>
            <button
              type="button"
              class="primary-action"
              :disabled="!review.report || downloading"
              @click="downloadReport"
            >
              <span v-if="downloading" class="button-spinner" />
              <el-icon v-else><Download /></el-icon>
              {{ downloading ? '正在生成下载…' : '下载 Word 报告' }}
            </button>
          </div>
        </header>

        <div v-if="review.analysis_meta?.llm_engine?.is_demo" class="inline-notice inline-notice--demo fade-up">
          <span class="inline-notice__icon"><el-icon><InfoFilled /></el-icon></span>
          <div>
            <strong>本次使用离线演示引擎</strong>
            <p>未调用外部大模型，结果仅用于体验流程。配置真实模型后，可获得语义级条款研判与更丰富的新增风险。</p>
          </div>
          <span class="inline-notice__tag">DEMO</span>
        </div>

        <div
          v-for="warning in analysisWarnings"
          :key="warning.title"
          class="inline-notice inline-notice--warning fade-up"
        >
          <span class="inline-notice__icon"><el-icon><Warning /></el-icon></span>
          <div>
            <strong>{{ warning.title }}</strong>
            <p>{{ warning.text }}</p>
          </div>
        </div>

        <div v-if="!review.report" class="inline-notice inline-notice--warning fade-up">
          <span class="inline-notice__icon"><el-icon><Document /></el-icon></span>
          <div>
            <strong>审查结果已生成，但报告文件缺失</strong>
            <p>{{ review.error_message || '可以重新发起审查来生成一份新的 Word 报告。' }}</p>
          </div>
        </div>

        <section class="verdict-card fade-up">
          <div class="verdict-score" :class="riskClass(review.overall_risk_level)">
            <div class="verdict-score__ring" :style="scoreRingStyle">
              <div class="verdict-score__inner">
                <strong>{{ review.risk_score }}</strong>
                <span>风险指数</span>
              </div>
            </div>
            <span class="verdict-score__caption">OUT OF 100</span>
          </div>

          <div class="verdict-copy">
            <div class="verdict-copy__top">
              <RiskBadge :level="review.overall_risk_level" />
              <span v-if="contractType.label" class="verdict-copy__type">{{ contractType.label }}</span>
              <span class="verdict-copy__engine">{{ review.engine_mode }}</span>
            </div>
            <h2>{{ verdictHeadline }}</h2>
            <p>{{ review.summary }}</p>
            <div class="verdict-meta">
              <span><i />规则初筛命中 {{ review.rule_hit_count }} 项</span>
              <span><i />模型研判命中 {{ review.llm_hit_count }} 项</span>
              <span v-if="conflicts.length"><i />双引擎分歧 {{ conflicts.length }} 项</span>
              <span><i />耗时 {{ formatDuration(review.elapsed_ms) }}</span>
            </div>
          </div>

          <div class="verdict-counts">
            <div class="verdict-count verdict-count--high">
              <span>高风险</span>
              <strong>{{ review.high_count }}</strong>
              <small>优先修订</small>
            </div>
            <div class="verdict-count verdict-count--medium">
              <span>中风险</span>
              <strong>{{ review.medium_count }}</strong>
              <small>建议关注</small>
            </div>
            <div class="verdict-count verdict-count--low">
              <span>低风险</span>
              <strong>{{ review.low_count }}</strong>
              <small>酌情优化</small>
            </div>
          </div>
        </section>

        <div class="content-tabs fade-up">
          <button
            v-for="tab in tabs"
            :key="tab.key"
            type="button"
            :class="{ active: activeTab === tab.key }"
            @click="activeTab = tab.key"
          >
            {{ tab.label }}
            <span v-if="tab.count !== undefined">{{ tab.count }}</span>
          </button>
          <div class="content-tabs__meta">
            <el-icon><Clock /></el-icon>
            审查于 {{ formatDateTime(review.finished_at) }}
          </div>
        </div>

        <div class="detail-grid">
          <div class="detail-main">
            <!-- 风险清单 -->
            <section v-if="activeTab === 'risks'" class="tab-pane fade-up">
              <div class="risk-toolbar">
                <div class="severity-filter">
                  <button
                    v-for="filter in severityOptions"
                    :key="filter.value"
                    type="button"
                    :class="[{ active: severity === filter.value }, filter.class]"
                    @click="severity = filter.value"
                  >
                    {{ filter.label }}
                    <span>{{ filter.count }}</span>
                  </button>
                </div>
                <div class="risk-toolbar__right">
                  <el-select v-model="category" size="small" class="category-select">
                    <el-option label="全部分类" value="" />
                    <el-option v-for="item in categories" :key="item" :label="item" :value="item" />
                  </el-select>
                  <el-input
                    v-model="riskKeyword"
                    size="small"
                    placeholder="搜索风险或条款"
                    clearable
                    :prefix-icon="Search"
                  />
                </div>
              </div>

              <div v-if="filteredRisks.length" class="risk-list">
                <div class="risk-list__summary">
                  <span>当前显示 <strong>{{ filteredRisks.length }}</strong> 项风险</span>
                  <span class="risk-list__hint">点击风险卡片查看原文依据与修改建议</span>
                </div>
                <RiskAccordionItem
                  v-for="(risk, index) in filteredRisks"
                  :key="risk.id"
                  :risk="risk"
                  :index="index + 1"
                  :expanded="expandedRiskId === risk.id"
                  :conflict="conflictsByRule[risk.rule_id] || null"
                  @toggle="toggleRisk(risk.id)"
                />
              </div>

              <EmptyState
                v-else
                :title="review.risks.length ? '没有符合筛选条件的风险' : '未发现明确风险项'"
                :description="
                  review.risks.length
                    ? '尝试调整风险等级或搜索关键词。'
                    : '规则引擎和大模型均未识别到明确风险，但仍建议结合交易背景进行人工复核。'
                "
              >
                <el-button v-if="review.risks.length" plain @click="resetRiskFilters">清空筛选</el-button>
              </EmptyState>
            </section>

            <!-- 劳动合同专项 -->
            <section v-else-if="activeTab === 'labor'" class="tab-pane fade-up">
              <div class="glossary-head">
                <div>
                  <span class="eyebrow">Labor contract focus</span>
                  <h2>劳动合同重点条款</h2>
                  <p>
                    系统识别到本合同为劳动合同，重点核对试用期、劳动合同期限、社会保险、竞业限制、服务期和由劳动者承担违约金的约定。以下仅展示劳动用工类风险，点击卡片可查看原文与修改建议。
                  </p>
                </div>
                <span class="glossary-head__count">{{ laborRisks.length }} 项</span>
              </div>
              <div v-if="laborRisks.length" class="risk-list">
                <RiskAccordionItem
                  v-for="(risk, index) in laborRisks"
                  :key="risk.id"
                  :risk="risk"
                  :index="index + 1"
                  :expanded="expandedRiskId === risk.id"
                  :conflict="conflictsByRule[risk.rule_id] || null"
                  @toggle="toggleRisk(risk.id)"
                />
              </div>
              <EmptyState
                v-else
                title="未识别到劳动用工类风险"
                description="这不代表合同完全没有问题，仍建议结合具体岗位、工资和用工地情况逐条核对。"
              />
            </section>

            <!-- 法律术语通俗解释 -->
            <section v-else-if="activeTab === 'glossary'" class="tab-pane fade-up">
              <div class="glossary-head">
                <div>
                  <span class="eyebrow">Plain-language glossary</span>
                  <h2>把法律术语翻译成大白话</h2>
                  <p>
                    系统从合同中识别出 {{ glossary.length }} 个高频法律术语，结合原文语境说明它对你的实际影响。
                    解释仅用于帮助理解，不构成针对具体情形的法律意见。
                  </p>
                </div>
                <span class="glossary-head__count">{{ glossary.length }} 个术语</span>
              </div>

              <div v-if="glossary.length" class="glossary-list">
                <article v-for="(item, index) in glossary" :key="item.term" class="glossary-card">
                  <div class="glossary-card__index">{{ String(index + 1).padStart(2, '0') }}</div>
                  <div class="glossary-card__body">
                    <div class="glossary-card__top">
                      <h3>{{ item.term }}</h3>
                      <span class="glossary-card__category">{{ item.category }}</span>
                    </div>
                    <p class="glossary-card__explain">{{ item.explanation }}</p>
                    <blockquote v-if="item.context" class="glossary-card__context">
                      原文语境：“{{ item.context }}”
                    </blockquote>
                    <div class="glossary-card__meta">
                      <span class="glossary-card__location">
                        <el-icon><Document /></el-icon>{{ item.clause_title || '合同全文' }}
                      </span>
                      <span v-if="item.scope">适用提示：{{ item.scope }}</span>
                    </div>
                  </div>
                </article>
              </div>
              <EmptyState
                v-else
                title="未匹配到高频术语"
                description="本次合同文本中没有匹配到术语词库中的常见法律术语，你仍可在“合同条款”中查看原文，或查看“风险清单”中的大白话说明。"
              />
            </section>

            <!-- 合同条款 -->
            <section v-else-if="activeTab === 'clauses'" class="tab-pane fade-up">
              <div class="clause-head">
                <div>
                  <span class="eyebrow">Contract clauses</span>
                  <h2>合同原文与条款索引</h2>
                  <p>共 {{ review.clauses.length }} 个条款，系统已自动按编号切分并定位风险。</p>
                </div>
                <span class="clause-head__count">{{ review.contract.char_count.toLocaleString() }} 字</span>
              </div>

              <div v-if="review.clauses.length" class="clause-list">
                <article v-for="clause in pagedClauses" :key="clause.index" class="clause-card">
                  <div class="clause-card__rail">
                    <span>{{ String(clause.index).padStart(2, '0') }}</span>
                    <i />
                  </div>
                  <div class="clause-card__copy">
                    <div class="clause-card__top">
                      <h3>{{ clause.title }}</h3>
                      <button
                        v-if="clauseRiskMap[clause.index]?.length"
                        type="button"
                        class="clause-risk-link"
                        @click="focusClauseRisks(clause.index)"
                      >
                        {{ clauseRiskMap[clause.index].length }} 项关联风险
                        <el-icon><ArrowRight /></el-icon>
                      </button>
                    </div>
                    <p>{{ clause.content }}</p>
                  </div>
                </article>
              </div>
              <EmptyState v-else title="没有可展示的条款" description="合同文本可能在解析阶段被截断，请查看审查方法中的解析信息。" />

              <div v-if="review.clauses.length > clausePageSize" class="clause-pagination">
                <span>第 {{ clausePage }} / {{ clausePageCount }} 页</span>
                <el-pagination
                  v-model:current-page="clausePage"
                  :page-size="clausePageSize"
                  :total="review.clauses.length"
                  layout="prev, pager, next"
                  background
                  small
                />
              </div>
            </section>

            <!-- 审查方法 -->
            <section v-else-if="activeTab === 'method'" class="tab-pane fade-up">
              <div class="method-heading">
                <span class="eyebrow">Methodology</span>
                <h2>这份结果是如何得出的</h2>
                <p>规则引擎负责可解释的初筛，大模型负责语义层面的复核与补充，最终由整合层消除重复并统一风险等级。</p>
              </div>

              <div class="method-grid">
                <article class="method-card">
                  <span class="method-card__number">01</span>
                  <div class="method-card__head">
                    <span class="method-card__icon"><el-icon><Operation /></el-icon></span>
                    <div>
                      <h3>规则引擎初筛</h3>
                      <span>RULE ENGINE</span>
                    </div>
                  </div>
                  <p>通过领域关键词、正则表达式与缺失条款检测，对合同进行稳定的第一轮风险扫描。</p>
                  <div class="method-data">
                    <div><span>规则版本</span><strong>{{ ruleMeta.version || '—' }}</strong></div>
                    <div><span>加载规则</span><strong>{{ ruleMeta.rule_count || 0 }} 条</strong></div>
                    <div><span>初筛命中</span><strong>{{ ruleMeta.hits || 0 }} 项</strong></div>
                    <div><span>扫描条款</span><strong>{{ ruleMeta.scanned_clauses || 0 }} 个</strong></div>
                  </div>
                </article>

                <article class="method-card">
                  <span class="method-card__number">02</span>
                  <div class="method-card__head">
                    <span class="method-card__icon"><el-icon><MagicStick /></el-icon></span>
                    <div>
                      <h3>大模型研判</h3>
                      <span>LLM ENGINE</span>
                    </div>
                  </div>
                  <p>将合同原文与规则初筛结果一起送入模型，复核真实风险、过滤误报，并发现规则未覆盖的语义风险。</p>
                  <div class="method-data">
                    <div><span>模型</span><strong>{{ llmMeta.model || '未启用' }}</strong></div>
                    <div><span>调用次数</span><strong>{{ llmMeta.calls || 0 }} 次</strong></div>
                    <div><span>模型命中</span><strong>{{ review.llm_hit_count }} 项</strong></div>
                    <div><span>耗时</span><strong>{{ formatDuration(llmMeta.duration_ms) }}</strong></div>
                  </div>
                </article>

                <article class="method-card method-card--wide">
                  <span class="method-card__number">03</span>
                  <div class="method-card__head">
                    <span class="method-card__icon"><el-icon><DataAnalysis /></el-icon></span>
                    <div>
                      <h3>跨引擎结果整合</h3>
                      <span>FUSION</span>
                    </div>
                  </div>
                  <p>根据条款位置、原文证据相似度与风险主题进行归并。双引擎共同确认的风险会被标记，并在报告中优先呈现。</p>
                  <div class="method-data method-data--four">
                    <div><span>规则原始命中</span><strong>{{ mergeMeta.raw_rule_findings || 0 }}</strong></div>
                    <div><span>模型原始命中</span><strong>{{ mergeMeta.raw_llm_findings || 0 }}</strong></div>
                    <div><span>双引擎确认</span><strong>{{ mergeMeta.dual_confirmed || 0 }}</strong></div>
                    <div><span>最终风险项</span><strong>{{ mergeMeta.final_count || 0 }}</strong></div>
                  </div>
                </article>
              </div>

              <div v-if="conflicts.length" class="conflict-panel">
                <div class="conflict-panel__head">
                  <div>
                    <span class="eyebrow">Conflict resolution</span>
                    <h3>双引擎分歧处理</h3>
                  </div>
                  <span class="conflict-panel__count">{{ conflicts.length }} 项</span>
                </div>
                <p class="conflict-panel__intro">
                  同一事实的规则初筛与大模型判断不一致时，系统只给出一个最终等级：规则引擎结论优先；若模型提示更高风险，则按从严原则采用较高等级，并在此透明说明，避免报告出现相互矛盾的说法。
                </p>
                <div class="conflict-panel__list">
                  <div
                    v-for="(item, index) in conflicts"
                    :key="`${item.rule_id}-${index}`"
                    class="conflict-row"
                  >
                    <div class="conflict-row__title">
                      <strong>{{ item.title }}</strong>
                      <span>{{ item.clause_title || '合同全文' }}</span>
                    </div>
                    <div class="conflict-row__levels">
                      <span>规则引擎</span>
                      <RiskBadge :level="item.rule_severity" />
                      <el-icon><ArrowRight /></el-icon>
                      <span>大模型</span>
                      <RiskBadge :level="item.llm_severity" />
                      <el-icon><ArrowRight /></el-icon>
                      <span>最终结论</span>
                      <RiskBadge :level="item.final_severity" />
                    </div>
                    <p>{{ item.resolution }}</p>
                  </div>
                </div>
              </div>

              <div class="file-info-card">
                <div class="file-info-card__head">
                  <span><el-icon><Document /></el-icon>文件与解析信息</span>
                  <span class="file-info-card__type">{{ review.contract.file_type.toUpperCase() }}</span>
                </div>
                <div class="file-info-grid">
                  <div><span>原始文件名</span><strong>{{ review.contract.original_filename }}</strong></div>
                  <div><span>文件大小</span><strong>{{ formatFileSize(review.contract.file_size) }}</strong></div>
                  <div><span>页数</span><strong>{{ review.contract.page_count }}</strong></div>
                  <div><span>有效字符</span><strong>{{ formatNumber(review.contract.char_count) }}</strong></div>
                  <div><span>条款数量</span><strong>{{ review.contract.clause_count }}</strong></div>
                  <div><span>审查完成时间</span><strong>{{ formatDateTime(review.finished_at) }}</strong></div>
                </div>
              </div>

              <div class="disclaimer-card">
                <span>审查声明</span>
                <p>{{ meta.disclaimer || '本报告由合同慧眼自动生成，仅供合同审阅参考，不构成正式法律意见。' }}</p>
              </div>
            </section>
          </div>

          <aside class="detail-aside">
            <div class="report-card">
              <span class="report-card__eyebrow">Review report</span>
              <div class="report-sheet" aria-hidden="true">
                <span class="report-sheet__fold" />
                <span class="report-sheet__line w80" />
                <span class="report-sheet__line w60" />
                <span class="report-sheet__seal">审</span>
              </div>
              <h3>完整审查报告</h3>
              <p v-if="review.report">
                Word 文档 · {{ formatFileSize(review.report.file_size) }}<br />
                {{ formatDateTime(review.report.generated_at) }}
              </p>
              <p v-else>本次审查未成功生成报告文件。</p>
              <button
                type="button"
                class="report-download"
                :disabled="!review.report || downloading"
                @click="downloadReport"
              >
                <span v-if="downloading" class="button-spinner button-spinner--dark" />
                <el-icon v-else><Download /></el-icon>
                {{ downloading ? '准备下载…' : review.report ? '下载 Word 报告' : '暂无可下载报告' }}
              </button>
              <span class="report-card__note">包含风险概览、原文依据、修改建议与法律参考</span>
            </div>

            <div class="aside-card">
              <div class="aside-card__head">
                <h3>风险构成</h3>
                <span>{{ review.risk_count }} 项</span>
              </div>
              <div class="risk-stackbar">
                <span
                  v-if="review.high_count"
                  class="high"
                  :style="{ width: `${severityPercent(review.high_count)}%` }"
                />
                <span
                  v-if="review.medium_count"
                  class="medium"
                  :style="{ width: `${severityPercent(review.medium_count)}%` }"
                />
                <span
                  v-if="review.low_count"
                  class="low"
                  :style="{ width: `${severityPercent(review.low_count)}%` }"
                />
              </div>
              <div class="risk-stack-legend">
                <span><i class="high" />高风险 <strong>{{ review.high_count }}</strong></span>
                <span><i class="medium" />中风险 <strong>{{ review.medium_count }}</strong></span>
                <span><i class="low" />低风险 <strong>{{ review.low_count }}</strong></span>
              </div>
              <div v-if="asideCategories.length" class="category-breakdown">
                <span class="category-breakdown__label">主要风险类别</span>
                <div v-for="item in asideCategories" :key="item.name" class="category-breakdown__row">
                  <span>{{ item.name }}</span>
                  <span class="category-breakdown__track">
                    <i :style="{ width: `${item.percent}%` }" />
                  </span>
                  <strong>{{ item.value }}</strong>
                </div>
              </div>
            </div>

            <div class="aside-card aside-card--engine">
              <div class="aside-card__head">
                <h3>审查引擎</h3>
                <span class="engine-dot"><i />已运行</span>
              </div>
              <div class="engine-row">
                <span>规则引擎</span>
                <strong>{{ ruleMeta.rule_count || 0 }} 条规则 · v{{ ruleMeta.version || '1.0' }}</strong>
              </div>
              <div class="engine-row">
                <span>大模型</span>
                <strong>{{ llmMeta.is_demo ? '离线演示引擎' : llmMeta.model || '未启用' }}</strong>
              </div>
              <div class="engine-row">
                <span>双引擎确认</span>
                <strong>{{ mergeMeta.dual_confirmed || 0 }} 项</strong>
              </div>
              <div class="engine-row">
                <span>审查耗时</span>
                <strong>{{ formatDuration(review.elapsed_ms) }}</strong>
              </div>
              <p v-if="llmMeta.errors?.length" class="engine-warning">
                <el-icon><Warning /></el-icon>
                {{ llmMeta.errors.length }} 个模型分段未成功返回，详见“审查方法”。
              </p>
            </div>

            <div class="aside-tip">
              <span class="aside-tip__mark">!</span>
              <p>自动审查不能替代律师判断。涉及重大金额、股权或数据合规时，请安排专业人工复核。</p>
            </div>
          </aside>
        </div>
      </template>
    </template>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  ArrowDown,
  ArrowLeft,
  ArrowRight,
  Check,
  Clock,
  DataAnalysis,
  Document,
  Download,
  InfoFilled,
  Lock,
  MagicStick,
  Operation,
  Refresh,
  Search,
  Warning,
} from '@element-plus/icons-vue'

import { contractApi, reviewApi } from '@/api'
import { getErrorMessage } from '@/api/http'
import EmptyState from '@/components/EmptyState.vue'
import RiskAccordionItem from '@/components/RiskAccordionItem.vue'
import RiskBadge from '@/components/RiskBadge.vue'
import {
  formatDateTime,
  formatDuration,
  formatFileSize,
  formatNumber,
  riskClass,
} from '@/utils/format'

const route = useRoute()
const router = useRouter()
const reviewId = Number(route.params.id)

const review = ref(null)
const loading = ref(true)
const loadError = ref('')
const downloading = ref(false)
const retrying = ref(false)
const rerunning = ref(false)

const activeTab = ref('risks')
const severity = ref('')
const category = ref('')
const riskKeyword = ref('')
const expandedRiskId = ref(null)
const clausePage = ref(1)
const clausePageSize = 6

let pollTimer = null
let pollInFlight = false
let pollFailures = 0

const paddedId = computed(() => String(reviewId).padStart(4, '0'))
const isProcessing = computed(() => ['queued', 'running'].includes(review.value?.status))
const isFailed = computed(() => review.value?.status === 'failed')
const meta = computed(() => review.value?.analysis_meta || {})
const ruleMeta = computed(() => meta.value.rule_engine || {})
const llmMeta = computed(() => meta.value.llm_engine || {})
const mergeMeta = computed(() => meta.value.merge || {})
const contractType = computed(() => meta.value.contract_type || {})
const glossary = computed(() =>
  Array.isArray(meta.value.glossary) ? meta.value.glossary : [],
)
const conflicts = computed(() =>
  Array.isArray(meta.value.conflicts) ? meta.value.conflicts : [],
)
const conflictsByRule = computed(() => {
  const map = {}
  for (const item of conflicts.value) {
    if (item.rule_id) map[item.rule_id] = item
  }
  return map
})
const laborRisks = computed(() =>
  (review.value?.risks || []).filter((item) => item.category === '劳动用工'),
)

const progressSteps = [
  { title: '规则引擎初筛', description: '提取条款并扫描风险关键词' },
  { title: '大模型深度研判', description: '结合原文复核规则命中与语义风险' },
  { title: '跨引擎风险整合', description: '去重、合并并统一风险等级' },
  { title: '生成 Word 审查报告', description: '整理证据与建议，写入审查记录' },
]

const activeStepIndex = computed(() => {
  const progress = review.value?.progress || 0
  if (progress < 34) return 0
  if (progress < 66) return 1
  if (progress < 86) return 2
  return 3
})

const scoreRingStyle = computed(() => {
  const score = Math.max(0, Math.min(100, review.value?.risk_score || 0))
  const colorMap = { 高风险: '#b23b34', 中风险: '#b97f38', 低风险: '#4c8569' }
  const color = colorMap[review.value?.overall_risk_level] || '#4c8569'
  return {
    background: `conic-gradient(${color} ${score * 3.6}deg, #eee8dc ${score * 3.6}deg)`,
  }
})

const verdictHeadline = computed(() => {
  if (!review.value) return ''
  const { high_count: high, medium_count: medium, risk_count: total } = review.value
  if (!total) return '未发现明确风险，但仍建议人工复核。'
  if (high > 0) return `发现 ${total} 项风险，其中 ${high} 项需要优先处理。`
  if (medium > 0) return `发现 ${total} 项风险，建议关注 ${medium} 项中风险条款。`
  return `发现 ${total} 项轻度风险，整体处于可控范围。`
})

const analysisWarnings = computed(() => {
  const warnings = []
  const llm = llmMeta.value
  if (!llm || !Object.keys(llm).length) return warnings
  if (!llm.available) {
    warnings.push({
      title: '本次未完成大模型审查',
      text: '规则引擎结果仍然有效，报告已降级为规则引擎结果。请检查模型接口配置后重新审查。',
    })
  } else if (llm.errors?.length) {
    warnings.push({
      title: '大模型部分分段未返回',
      text: `共 ${llm.errors.length} 个分段调用失败，已使用成功返回的内容与规则结果完成整合。`,
    })
  }
  if (llm.skipped_chars > 0) {
    warnings.push({
      title: '超长合同部分内容未送入模型',
      text: `约 ${llm.skipped_chars.toLocaleString()} 字超出模型分析额度，规则引擎仍扫描了全文。`,
    })
  }
  return warnings
})

const tabs = computed(() => {
  const items = [
    { key: 'risks', label: '风险清单', count: review.value?.risks?.length || 0 },
  ]
  if (contractType.value.code === 'labor') {
    items.push({ key: 'labor', label: '劳动专项', count: laborRisks.value.length })
  }
  items.push(
    { key: 'glossary', label: '术语解释', count: glossary.value.length },
    { key: 'clauses', label: '合同条款', count: review.value?.clauses?.length || 0 },
    { key: 'method', label: '审查方法' },
  )
  return items
})

const severityOptions = computed(() => {
  const risks = review.value?.risks || []
  return [
    { value: '', label: '全部', count: risks.length, class: 'all' },
    {
      value: '高风险',
      label: '高风险',
      count: risks.filter((item) => item.severity === '高风险').length,
      class: 'high',
    },
    {
      value: '中风险',
      label: '中风险',
      count: risks.filter((item) => item.severity === '中风险').length,
      class: 'medium',
    },
    {
      value: '低风险',
      label: '低风险',
      count: risks.filter((item) => item.severity === '低风险').length,
      class: 'low',
    },
  ]
})

const categories = computed(() =>
  [...new Set((review.value?.risks || []).map((item) => item.category))].filter(Boolean),
)

const filteredRisks = computed(() => {
  let list = review.value?.risks || []
  if (severity.value) list = list.filter((item) => item.severity === severity.value)
  if (category.value) list = list.filter((item) => item.category === category.value)
  const keyword = riskKeyword.value.trim().toLowerCase()
  if (keyword) {
    list = list.filter((item) =>
      [item.title, item.evidence, item.explanation, item.category, item.clause_title]
        .filter(Boolean)
        .some((value) => String(value).toLowerCase().includes(keyword)),
    )
  }
  return list
})

const clausePageCount = computed(() =>
  Math.max(1, Math.ceil((review.value?.clauses?.length || 0) / clausePageSize)),
)

const pagedClauses = computed(() => {
  const start = (clausePage.value - 1) * clausePageSize
  return (review.value?.clauses || []).slice(start, start + clausePageSize)
})

const clauseRiskMap = computed(() => {
  const map = {}
  for (const risk of review.value?.risks || []) {
    if (risk.clause_index == null) continue
    if (!map[risk.clause_index]) map[risk.clause_index] = []
    map[risk.clause_index].push(risk)
  }
  return map
})

const asideCategories = computed(() => {
  const counts = new Map()
  for (const risk of review.value?.risks || []) {
    counts.set(risk.category, (counts.get(risk.category) || 0) + 1)
  }
  const max = Math.max(...counts.values(), 1)
  return [...counts.entries()]
    .sort((a, b) => b[1] - a[1])
    .slice(0, 4)
    .map(([name, value]) => ({
      name,
      value,
      percent: Math.max(9, Math.round((value / max) * 100)),
    }))
})

function severityPercent(count) {
  const total = review.value?.risk_count || 0
  return total ? Math.max(3, (count / total) * 100) : 0
}

function toggleRisk(id) {
  expandedRiskId.value = expandedRiskId.value === id ? null : id
}

function resetRiskFilters() {
  severity.value = ''
  category.value = ''
  riskKeyword.value = ''
}

function focusClauseRisks(clauseIndex) {
  const risks = clauseRiskMap.value[clauseIndex] || []
  if (!risks.length) return
  severity.value = ''
  category.value = ''
  riskKeyword.value = ''
  activeTab.value = 'risks'
  expandedRiskId.value = risks[0].id
  nextTick(() => {
    window.setTimeout(() => {
      document.getElementById(`risk-${risks[0].id}`)?.scrollIntoView({
        behavior: 'smooth',
        block: 'center',
      })
    }, 80)
  })
}

watch(filteredRisks, (list) => {
  if (!list.length) {
    expandedRiskId.value = null
    return
  }
  if (!list.some((item) => item.id === expandedRiskId.value)) {
    expandedRiskId.value = list[0].id
  }
})

watch(clausePage, () => {
  document.querySelector('.clause-list')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
})

async function fetchReview(silent = false) {
  if (!silent) loading.value = true
  loadError.value = ''
  try {
    const { data } = await reviewApi.detail(reviewId)
    review.value = data
    if (data.status === 'queued' || data.status === 'running') {
      startPolling()
    } else {
      stopPolling()
    }
    if (data.risks?.length && !expandedRiskId.value) {
      expandedRiskId.value = data.risks[0].id
    }
  } catch (error) {
    if (!silent) {
      loadError.value = getErrorMessage(error, '审查记录加载失败')
    }
  } finally {
    if (!silent) loading.value = false
  }
}

function startPolling() {
  if (pollTimer) return
  pollFailures = 0
  pollTimer = window.setInterval(pollStatus, 1600)
}

function stopPolling() {
  if (pollTimer) {
    window.clearInterval(pollTimer)
    pollTimer = null
  }
}

async function pollStatus() {
  if (pollInFlight) return
  pollInFlight = true
  try {
    const { data } = await reviewApi.status(reviewId)
    if (review.value) {
      review.value = {
        ...review.value,
        status: data.status,
        stage: data.stage,
        progress: data.progress,
        risk_count: data.risk_count,
        high_count: data.high_count,
        overall_risk_level: data.overall_risk_level,
        error_message: data.error_message,
      }
    }
    pollFailures = 0
    if (data.status === 'completed' || data.status === 'failed') {
      stopPolling()
      await fetchReview(true)
    }
  } catch {
    pollFailures += 1
    if (pollFailures >= 6) stopPolling()
  } finally {
    pollInFlight = false
  }
}

async function downloadReport() {
  if (!review.value?.report || downloading.value) return
  downloading.value = true
  try {
    const filename = await reviewApi.downloadReport(
      review.value.id,
      review.value.report.file_name || '合同审查报告.docx',
    )
    ElMessage.success(`报告已开始下载：${filename}`)
  } catch (error) {
    ElMessage.error(error.message || '报告下载失败，请稍后重试。')
  } finally {
    downloading.value = false
  }
}

async function retryReview() {
  if (retrying.value) return
  retrying.value = true
  try {
    await reviewApi.retry(review.value.id)
    ElMessage.success('审查任务已重新开始')
    await fetchReview(true)
    startPolling()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '重新发起审查失败'))
  } finally {
    retrying.value = false
  }
}

async function rerunReview() {
  if (rerunning.value || !review.value?.contract?.id) return
  try {
    await ElMessageBox.confirm(
      '将基于同一份合同创建一次新的审查任务，原有审查记录会继续保留。是否继续？',
      '再次审查',
      {
        confirmButtonText: '开始新审查',
        cancelButtonText: '取消',
      },
    )
  } catch {
    return
  }
  rerunning.value = true
  try {
    const { data } = await contractApi.createReview(review.value.contract.id)
    ElMessage.success('新的审查任务已创建')
    await router.push({ name: 'review-detail', params: { id: data.review_id } })
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '发起新审查失败'))
  } finally {
    rerunning.value = false
  }
}

onMounted(() => fetchReview())
onBeforeUnmount(stopPolling)
</script>

<style scoped>
.detail-page {
  max-width: 1380px;
}

.detail-breadcrumb {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 21px;
  color: #979d96;
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.04em;
}

.detail-breadcrumb a {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: #7e8881;
  transition: color 0.18s ease;
}

.detail-breadcrumb a:hover {
  color: var(--teal);
}

.detail-skeleton {
  display: flex;
  flex-direction: column;
  gap: 24px;
  padding-top: 20px;
}

.detail-skeleton__grid {
  display: grid;
  grid-template-columns: 1.8fr 0.8fr;
  gap: 20px;
}

.detail-error {
  display: flex;
  min-height: 430px;
  align-items: center;
  flex-direction: column;
  justify-content: center;
  padding: 40px;
  text-align: center;
}

.detail-error__icon {
  display: grid;
  width: 55px;
  height: 55px;
  margin-bottom: 16px;
  place-items: center;
  border: 1px solid #e6cfc9;
  border-radius: 50%;
  background: var(--danger-bg);
  color: var(--danger);
  font-size: 24px;
}

.detail-error h1 {
  font-family: var(--font-serif);
  font-size: 25px;
  font-weight: 600;
}

.detail-error p {
  max-width: 500px;
  margin-top: 7px;
  color: var(--ink-muted);
  font-size: 11px;
}

.detail-error > div:last-child {
  display: flex;
  gap: 8px;
  margin-top: 20px;
}

/* ---------- processing ---------- */

.processing-card {
  display: grid;
  min-height: 520px;
  grid-template-columns: minmax(0, 1.2fr) minmax(330px, 0.8fr);
  overflow: hidden;
  border: 1px solid var(--line);
  border-radius: var(--radius-xl);
  background: var(--surface);
  box-shadow: var(--shadow-sm);
}

.processing-copy {
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 49px 50px;
}

.processing-kicker {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  color: var(--teal);
  font-family: var(--font-mono);
  font-size: 8px;
  font-weight: 600;
  letter-spacing: 0.14em;
}

.processing-kicker__pulse {
  position: relative;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--teal);
}

.processing-kicker__pulse::after {
  position: absolute;
  inset: -4px;
  border: 1px solid rgba(23, 104, 90, 0.25);
  border-radius: 50%;
  content: "";
  animation: ping 1.8s ease-out infinite;
}

@keyframes ping {
  0% {
    opacity: 0.8;
    transform: scale(0.7);
  }
  80%,
  100% {
    opacity: 0;
    transform: scale(1.5);
  }
}

.processing-copy h1 {
  margin-top: 16px;
  font-family: var(--font-serif);
  font-size: clamp(32px, 3.4vw, 45px);
  font-weight: 500;
  letter-spacing: -0.045em;
  line-height: 1.24;
}

.processing-subtitle {
  margin-top: 11px;
  color: var(--ink-soft);
  font-size: 11.5px;
  line-height: 1.7;
}

.processing-subtitle span {
  color: #a4a9a1;
  font-family: var(--font-mono);
  font-size: 8.5px;
}

.processing-progress {
  display: flex;
  align-items: flex-end;
  gap: 17px;
  margin-top: 33px;
}

.processing-progress__number {
  display: flex;
  align-items: flex-start;
  color: var(--ink);
  line-height: 1;
}

.processing-progress__number strong {
  font-family: var(--font-serif);
  font-size: 55px;
  font-weight: 500;
  letter-spacing: -0.06em;
}

.processing-progress__number span {
  margin: 6px 0 0 3px;
  color: var(--ink-muted);
  font-family: var(--font-mono);
  font-size: 10px;
}

.processing-progress__copy {
  display: flex;
  padding-bottom: 7px;
  flex-direction: column;
  gap: 2px;
}

.processing-progress__copy span {
  color: #a2a79f;
  font-size: 8px;
  letter-spacing: 0.05em;
}

.processing-progress__copy strong {
  color: var(--ink-soft);
  font-size: 11px;
  font-weight: 550;
}

.processing-progress__track {
  height: 4px;
  margin-top: 10px;
  overflow: hidden;
  border-radius: 99px;
  background: #eee8dc;
}

.processing-progress__track > span {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, #1b5849, #c09c64);
  position: relative;
  transition: width 0.7s cubic-bezier(0.22, 1, 0.36, 1);
}

.processing-progress__track > span::after {
  position: absolute;
  inset: 0;
  background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.45), transparent);
  content: "";
  animation: shine 2.1s ease-in-out infinite;
}

@keyframes shine {
  from {
    transform: translateX(-100%);
  }
  to {
    transform: translateX(100%);
  }
}

.processing-steps {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 13px 17px;
  margin-top: 29px;
}

.processing-steps li {
  display: flex;
  align-items: flex-start;
  gap: 9px;
}

.processing-steps__dot {
  display: grid;
  width: 23px;
  height: 23px;
  flex: 0 0 23px;
  place-items: center;
  border: 1px solid #e1d9ca;
  border-radius: 50%;
  background: #faf7f0;
  color: #a5a9a1;
  font-family: var(--font-mono);
  font-size: 7px;
}

.processing-steps li.is-active .processing-steps__dot {
  border-color: #b99d6a;
  background: #f6efe2;
  color: var(--gold-deep);
}

.processing-steps li.is-done .processing-steps__dot {
  border-color: #c8dcd3;
  background: #eff7f2;
  color: var(--success);
}

.processing-steps li > div {
  display: flex;
  flex-direction: column;
  gap: 1px;
  padding-top: 1px;
}

.processing-steps strong {
  color: #8d958f;
  font-size: 9.5px;
  font-weight: 500;
}

.processing-steps li.is-active strong,
.processing-steps li.is-done strong {
  color: var(--ink);
}

.processing-steps small {
  color: #aaada7;
  font-size: 7.5px;
  line-height: 1.5;
}

.processing-note {
  display: flex;
  align-items: flex-start;
  gap: 5px;
  margin-top: 27px;
  padding-top: 17px;
  border-top: 1px solid #f0ebe1;
  color: #9ea39c;
  font-size: 8.5px;
  line-height: 1.7;
}

.processing-note :deep(.el-icon) {
  flex: 0 0 auto;
  margin-top: 2px;
}

.processing-visual {
  position: relative;
  display: grid;
  overflow: hidden;
  place-items: center;
  background:
    radial-gradient(circle at 55% 42%, rgba(201, 161, 94, 0.16), transparent 17rem),
    linear-gradient(150deg, #183f35 0%, #0d2c25 100%);
}

.processing-visual::before {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(242, 236, 222, 0.055) 1px, transparent 1px),
    linear-gradient(90deg, rgba(242, 236, 222, 0.055) 1px, transparent 1px);
  background-size: 44px 44px;
  content: "";
  mask-image: radial-gradient(circle, black, transparent 75%);
}

.processing-orbit {
  position: absolute;
  top: 50%;
  left: 50%;
  border: 1px solid rgba(201, 161, 94, 0.13);
  border-radius: 50%;
  transform: translate(-50%, -50%);
}

.processing-orbit--one {
  width: 390px;
  height: 390px;
}

.processing-orbit--two {
  width: 470px;
  height: 470px;
  border-style: dashed;
  border-color: rgba(242, 236, 222, 0.07);
  animation: orbit-rotate 45s linear infinite;
}

@keyframes orbit-rotate {
  to {
    transform: translate(-50%, -50%) rotate(360deg);
  }
}

.processing-sheet {
  position: relative;
  z-index: 2;
  width: 258px;
  height: 335px;
  padding: 27px 25px;
  overflow: hidden;
  border-radius: 4px;
  background: #f9f4e9;
  box-shadow: 0 32px 65px rgba(0, 0, 0, 0.35);
  transform: rotate(-2deg);
}

.processing-sheet__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  color: #aba291;
  font-family: var(--font-mono);
  font-size: 5.5px;
  letter-spacing: 0.09em;
}

.processing-sheet__head i {
  font-style: normal;
}

.processing-sheet__title {
  width: 56%;
  height: 9px;
  margin-top: 23px;
  border-radius: 2px;
  background: #c8bda8;
}

.processing-sheet__line {
  height: 4px;
  margin-top: 9px;
  border-radius: 99px;
  background: #e2dacb;
}

.processing-sheet__line.w92 {
  width: 92%;
}

.processing-sheet__line.w86 {
  width: 86%;
}

.processing-sheet__line.w80 {
  width: 80%;
}

.processing-sheet__line.w74 {
  width: 74%;
}

.processing-sheet__line.w68 {
  width: 68%;
}

.processing-sheet__line.w52 {
  width: 52%;
}

.processing-sheet__clause {
  position: relative;
  margin: 19px 0;
  padding: 14px 12px;
  border: 1px solid #ead9ba;
  border-radius: 3px;
  background: #fbf1df;
}

.processing-sheet__clause .processing-sheet__line {
  background: #ded2bd;
}

.processing-sheet__risk {
  display: inline-block;
  margin-top: 7px;
  padding: 2px 5px;
  border-radius: 2px;
  background: #b85447;
  color: #fff7f3;
  font-family: var(--font-mono);
  font-size: 5.5px;
  letter-spacing: 0.08em;
}

.processing-sheet__stamp {
  position: absolute;
  right: 22px;
  bottom: 20px;
  display: grid;
  width: 46px;
  height: 46px;
  place-items: center;
  border: 2px solid rgba(178, 59, 52, 0.26);
  border-radius: 50%;
  color: rgba(178, 59, 52, 0.35);
  font-family: var(--font-serif);
  font-size: 20px;
  transform: rotate(-12deg);
}

.processing-scanline {
  position: absolute;
  right: 0;
  left: 0;
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(219, 174, 104, 0.95), transparent);
  box-shadow: 0 0 13px rgba(219, 174, 104, 0.55);
  animation: doc-scan 4.8s ease-in-out infinite;
}

@keyframes doc-scan {
  0%,
  100% {
    top: 8%;
    opacity: 0.2;
  }
  50% {
    top: 92%;
    opacity: 0.95;
  }
}

.processing-chip {
  position: absolute;
  z-index: 3;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 10px;
  border: 1px solid rgba(201, 161, 94, 0.17);
  border-radius: 5px;
  background: rgba(17, 48, 40, 0.83);
  color: rgba(246, 240, 227, 0.63);
  font-size: 8px;
  box-shadow: 0 8px 22px rgba(0, 0, 0, 0.16);
  backdrop-filter: blur(7px);
}

.processing-chip--a {
  top: 19%;
  right: 7%;
}

.processing-chip--b {
  bottom: 18%;
  left: 5%;
}

.processing-chip__dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: #d2ab6d;
  animation: pulse-dot 1.8s ease-in-out infinite;
}

.processing-chip__spinner {
  width: 8px;
  height: 8px;
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-top-color: #d2ab6d;
  border-radius: 50%;
  animation: spin 0.9s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

@keyframes pulse-dot {
  0%,
  100% {
    box-shadow: 0 0 0 0 rgba(210, 171, 109, 0.2);
  }
  50% {
    box-shadow: 0 0 0 4px rgba(210, 171, 109, 0.03);
  }
}

.processing-coordinate {
  position: absolute;
  right: 22px;
  bottom: 20px;
  color: rgba(241, 235, 222, 0.16);
  font-family: var(--font-mono);
  font-size: 6px;
  letter-spacing: 0.1em;
}

.processing-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 13px;
  padding: 0 4px;
  color: #a0a59e;
  font-size: 8px;
}

.processing-foot span {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}

.processing-foot span:last-child {
  cursor: pointer;
}

.processing-foot span:last-child:hover {
  color: var(--teal);
}

/* ---------- failed ---------- */

.failed-card {
  display: grid;
  grid-template-columns: minmax(260px, 0.72fr) minmax(0, 1.28fr);
  overflow: hidden;
  border: 1px solid #ebd6d1;
  border-radius: var(--radius-xl);
  background: var(--surface);
}

.failed-card__visual {
  display: flex;
  min-height: 390px;
  align-items: center;
  flex-direction: column;
  justify-content: center;
  background:
    radial-gradient(circle at 50% 42%, rgba(178, 59, 52, 0.12), transparent 13rem),
    #f9f1ea;
}

.failed-seal {
  display: grid;
  width: 85px;
  height: 85px;
  place-items: center;
  border: 1px solid #e5bfb7;
  border-radius: 50%;
  background: rgba(255, 253, 248, 0.58);
  color: var(--danger);
  font-size: 33px;
}

.failed-card__visual > span {
  margin-top: 17px;
  color: #b58d80;
  font-family: var(--font-mono);
  font-size: 7px;
  letter-spacing: 0.2em;
}

.failed-card__copy {
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 46px 48px;
}

.failed-card__copy h1 {
  margin-top: 13px;
  font-family: var(--font-serif);
  font-size: 34px;
  font-weight: 500;
  letter-spacing: -0.04em;
}

.failed-card__copy > p {
  max-width: 540px;
  margin-top: 12px;
  color: var(--ink-muted);
  font-size: 10.5px;
  line-height: 1.85;
}

.failed-reason {
  margin-top: 19px;
  padding: 13px 15px;
  border: 1px solid #efdcd6;
  border-radius: 8px;
  background: #fcf6f2;
}

.failed-reason > span {
  color: #b28377;
  font-size: 8px;
  font-weight: 600;
  letter-spacing: 0.06em;
}

.failed-reason p {
  margin-top: 3px;
  color: #77625c;
  font-family: var(--font-mono);
  font-size: 9px;
  line-height: 1.7;
  word-break: break-word;
}

.failed-actions {
  display: flex;
  gap: 8px;
  margin-top: 22px;
}

.primary-action {
  display: inline-flex;
  min-height: 38px;
  align-items: center;
  gap: 6px;
  padding: 0 15px;
  border: 1px solid var(--forest);
  border-radius: 8px;
  background: var(--forest);
  color: #fbf6ea;
  cursor: pointer;
  font-size: 10.5px;
  font-weight: 550;
  box-shadow: 0 6px 15px rgba(18, 59, 50, 0.13);
  transition: background 0.18s ease, transform 0.18s ease, opacity 0.18s ease;
}

.primary-action:hover:not(:disabled) {
  background: var(--teal-dark);
  transform: translateY(-1px);
}

.primary-action:disabled {
  cursor: not-allowed;
  opacity: 0.48;
}

.ghost-action,
.outline-action {
  display: inline-flex;
  min-height: 38px;
  align-items: center;
  gap: 6px;
  padding: 0 14px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--surface);
  color: var(--ink-soft);
  cursor: pointer;
  font-size: 10.5px;
  transition: border-color 0.18s ease, background 0.18s ease;
}

.ghost-action:hover,
.outline-action:hover:not(:disabled) {
  border-color: var(--line-strong);
  background: var(--surface-soft);
}

.outline-action:disabled {
  cursor: wait;
  opacity: 0.6;
}

.button-spinner {
  width: 12px;
  height: 12px;
  border: 1.5px solid rgba(255, 255, 255, 0.26);
  border-top-color: currentColor;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

.button-spinner--dark {
  border-color: rgba(18, 59, 50, 0.18);
  border-top-color: var(--forest);
}

/* ---------- completed header ---------- */

.review-header {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 25px;
  margin-bottom: 16px;
}

.review-header__copy {
  min-width: 0;
}

.review-header__copy h1 {
  margin-top: 8px;
  overflow: hidden;
  font-family: var(--font-serif);
  font-size: clamp(28px, 3.2vw, 40px);
  font-weight: 600;
  letter-spacing: -0.04em;
  line-height: 1.25;
  text-overflow: ellipsis;
}

.review-header__meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 7px;
  margin-top: 8px;
  color: #979d96;
  font-size: 8.5px;
}

.review-header__meta span:nth-child(3),
.review-header__meta span:nth-child(5),
.review-header__meta span:nth-child(7) {
  font-family: var(--font-mono);
}

.review-header__meta i {
  width: 2px;
  height: 2px;
  border-radius: 50%;
  background: #c5bdb0;
}

.review-header__actions {
  display: flex;
  flex: 0 0 auto;
  gap: 8px;
}

.inline-notice {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  margin-bottom: 13px;
  padding: 11px 13px;
  border-radius: 9px;
}

.inline-notice--demo {
  border: 1px solid #e4d5ba;
  background: #fbf4e7;
}

.inline-notice--warning {
  border: 1px solid #ebd9cd;
  background: #fcf5ef;
}

.inline-notice__icon {
  display: grid;
  width: 22px;
  height: 22px;
  flex: 0 0 22px;
  place-items: center;
  border-radius: 50%;
  background: rgba(163, 106, 30, 0.1);
  color: var(--gold-deep);
  font-size: 12px;
}

.inline-notice--warning .inline-notice__icon {
  background: rgba(178, 59, 52, 0.08);
  color: #a8564b;
}

.inline-notice > div {
  flex: 1;
}

.inline-notice strong {
  color: #695738;
  font-size: 9.5px;
  font-weight: 600;
}

.inline-notice--warning strong {
  color: #785349;
}

.inline-notice p {
  margin-top: 1px;
  color: #927f5e;
  font-size: 8.5px;
  line-height: 1.65;
}

.inline-notice--warning p {
  color: #92776e;
}

.inline-notice__tag {
  color: #b4965e;
  font-family: var(--font-mono);
  font-size: 6.5px;
  letter-spacing: 0.1em;
}

/* ---------- verdict ---------- */

.verdict-card {
  display: grid;
  grid-template-columns: 158px minmax(0, 1fr) 208px;
  align-items: center;
  gap: 29px;
  padding: 25px 28px;
  border: 1px solid var(--line);
  border-radius: var(--radius-lg);
  background:
    radial-gradient(circle at 0 0, rgba(196, 149, 85, 0.065), transparent 15rem),
    var(--surface);
  box-shadow: var(--shadow-xs);
}

.verdict-score {
  display: flex;
  align-items: center;
  flex-direction: column;
  gap: 8px;
}

.verdict-score__ring {
  display: grid;
  width: 128px;
  height: 128px;
  place-items: center;
  border-radius: 50%;
}

.verdict-score__inner {
  display: flex;
  width: 110px;
  height: 110px;
  align-items: center;
  flex-direction: column;
  justify-content: center;
  border-radius: 50%;
  background: var(--surface);
  box-shadow: 0 0 0 1px rgba(226, 217, 202, 0.52);
}

.verdict-score__inner strong {
  color: var(--ink);
  font-family: var(--font-serif);
  font-size: 41px;
  font-weight: 500;
  letter-spacing: -0.055em;
  line-height: 1;
}

.verdict-score__inner span {
  margin-top: 5px;
  color: #949a93;
  font-size: 7.5px;
  letter-spacing: 0.06em;
}

.verdict-score__caption {
  color: #ada99f;
  font-family: var(--font-mono);
  font-size: 6.5px;
  letter-spacing: 0.12em;
}

.verdict-copy__top {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.verdict-copy__engine {
  max-width: 280px;
  overflow: hidden;
  color: #a0a59e;
  font-size: 8px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.verdict-copy__type {
  display: inline-flex;
  min-height: 21px;
  align-items: center;
  padding: 1px 8px;
  border: 1px solid #d7e1da;
  border-radius: 99px;
  background: #f3f7f4;
  color: #5f7468;
  font-size: 8px;
  font-weight: 600;
  white-space: nowrap;
}

.verdict-copy h2 {
  margin-top: 11px;
  color: var(--ink);
  font-family: var(--font-serif);
  font-size: clamp(19px, 2vw, 25px);
  font-weight: 600;
  letter-spacing: -0.025em;
  line-height: 1.4;
}

.verdict-copy > p {
  max-width: 660px;
  margin-top: 8px;
  color: #737f78;
  font-size: 9.5px;
  line-height: 1.8;
}

.verdict-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 14px;
  margin-top: 12px;
  color: #a0a49d;
  font-size: 8px;
}

.verdict-meta span {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.verdict-meta i {
  width: 3px;
  height: 3px;
  border-radius: 50%;
  background: #c8c0b1;
}

.verdict-counts {
  display: flex;
  flex-direction: column;
  gap: 5px;
  padding-left: 23px;
  border-left: 1px solid #eee8dc;
}

.verdict-count {
  display: grid;
  grid-template-columns: 1fr auto 54px;
  align-items: baseline;
  gap: 7px;
  padding: 4px 0;
  border-bottom: 1px dashed #f0ebe1;
}

.verdict-count:last-child {
  border-bottom: 0;
}

.verdict-count > span {
  color: #8d958f;
  font-size: 8.5px;
}

.verdict-count > strong {
  font-family: var(--font-serif);
  font-size: 24px;
  font-weight: 500;
  line-height: 1;
}

.verdict-count--high > strong {
  color: var(--danger);
}

.verdict-count--medium > strong {
  color: var(--amber);
}

.verdict-count--low > strong {
  color: var(--success);
}

.verdict-count small {
  color: #afb0aa;
  font-size: 7px;
  text-align: right;
}

/* ---------- tabs & layout ---------- */

.content-tabs {
  display: flex;
  align-items: center;
  gap: 3px;
  margin-top: 22px;
  border-bottom: 1px solid var(--line);
}

.content-tabs > button {
  position: relative;
  display: inline-flex;
  min-height: 45px;
  align-items: center;
  gap: 6px;
  padding: 0 17px;
  border: 0;
  background: transparent;
  color: #8e9790;
  cursor: pointer;
  font-size: 10.5px;
  font-weight: 500;
  transition: color 0.18s ease;
}

.content-tabs > button:hover {
  color: var(--ink);
}

.content-tabs > button.active {
  color: var(--ink);
  font-weight: 650;
}

.content-tabs > button.active::after {
  position: absolute;
  right: 15px;
  bottom: -1px;
  left: 15px;
  height: 2px;
  background: var(--gold);
  content: "";
}

.content-tabs > button > span {
  display: inline-grid;
  min-width: 17px;
  height: 17px;
  place-items: center;
  border-radius: 99px;
  background: #f0ebe1;
  color: #8f958e;
  font-family: var(--font-mono);
  font-size: 7px;
}

.content-tabs > button.active > span {
  background: #f2e9d9;
  color: var(--gold-deep);
}

.content-tabs__meta {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-left: auto;
  color: #a3a69f;
  font-family: var(--font-mono);
  font-size: 7px;
}

.detail-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.72fr) minmax(280px, 0.68fr);
  align-items: start;
  gap: 20px;
  margin-top: 20px;
}

.detail-main {
  min-width: 0;
}

/* ---------- risks ---------- */

.risk-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  margin-bottom: 13px;
  padding: 10px 12px;
  border: 1px solid var(--line);
  border-radius: 11px;
  background: var(--surface);
}

.severity-filter {
  display: flex;
  align-items: center;
  gap: 3px;
}

.severity-filter button {
  display: inline-flex;
  min-height: 27px;
  align-items: center;
  gap: 5px;
  padding: 0 9px;
  border: 1px solid transparent;
  border-radius: 6px;
  background: transparent;
  color: #8f978f;
  cursor: pointer;
  font-size: 8.5px;
  transition: background 0.18s ease, color 0.18s ease, border-color 0.18s ease;
}

.severity-filter button > span {
  font-family: var(--font-mono);
  font-size: 7px;
  opacity: 0.6;
}

.severity-filter button:hover {
  background: #f8f4eb;
}

.severity-filter button.active {
  border-color: var(--line);
  background: #f6f1e7;
  color: var(--ink);
  font-weight: 600;
}

.severity-filter button.active.high {
  border-color: #ecd0cc;
  background: var(--danger-bg);
  color: var(--danger);
}

.severity-filter button.active.medium {
  border-color: #ecdbba;
  background: var(--amber-bg);
  color: var(--amber);
}

.severity-filter button.active.low {
  border-color: #d4e4da;
  background: var(--success-bg);
  color: var(--success);
}

.risk-toolbar__right {
  display: flex;
  align-items: center;
  gap: 7px;
}

.category-select {
  width: 124px;
}

.risk-toolbar__right :deep(.el-select__wrapper),
.risk-toolbar__right :deep(.el-input__wrapper) {
  min-height: 29px;
  border-radius: 6px;
  background: #fbf8f1;
  box-shadow: 0 0 0 1px var(--line) inset;
  font-size: 9px;
}

.risk-toolbar__right :deep(.el-input__inner) {
  font-size: 9px;
}

.risk-toolbar__right :deep(.el-input) {
  width: 167px;
}

.risk-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.risk-list__summary {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 2px 3px 4px;
  color: #9ca19b;
  font-size: 8px;
}

.risk-list__summary strong {
  color: var(--ink-soft);
  font-family: var(--font-mono);
  font-weight: 500;
}

.risk-list__hint {
  color: #b0b2ab;
}

/* ---------- clauses ---------- */

.tab-pane {
  min-width: 0;
}

.clause-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20px;
  margin-bottom: 15px;
  padding: 18px 20px;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface);
}

.clause-head h2 {
  margin-top: 5px;
  font-family: var(--font-serif);
  font-size: 20px;
  font-weight: 600;
  letter-spacing: -0.025em;
}

.clause-head p {
  margin-top: 4px;
  color: #929991;
  font-size: 8.5px;
}

.clause-head__count {
  color: #a9aaa2;
  font-family: var(--font-mono);
  font-size: 8px;
}

.clause-list {
  display: flex;
  flex-direction: column;
  gap: 9px;
}

.clause-card {
  display: flex;
  gap: 14px;
  padding: 17px 19px;
  border: 1px solid var(--line);
  border-radius: 11px;
  background: var(--surface);
  transition: border-color 0.18s ease;
}

.clause-card:hover {
  border-color: var(--line-strong);
}

.clause-card__rail {
  display: flex;
  width: 28px;
  flex: 0 0 28px;
  align-items: center;
  flex-direction: column;
  gap: 6px;
}

.clause-card__rail span {
  color: #b5ad9d;
  font-family: var(--font-mono);
  font-size: 8px;
}

.clause-card__rail i {
  width: 1px;
  flex: 1;
  background: #ede6d9;
}

.clause-card__copy {
  min-width: 0;
  flex: 1;
}

.clause-card__top {
  display: flex;
  align-items: center;
  gap: 10px;
  justify-content: space-between;
}

.clause-card__top h3 {
  color: var(--ink);
  font-family: var(--font-serif);
  font-size: 13.5px;
  font-weight: 600;
}

.clause-risk-link {
  display: inline-flex;
  min-height: 22px;
  flex: 0 0 auto;
  align-items: center;
  gap: 3px;
  padding: 0 7px;
  border: 1px solid #ecdbd6;
  border-radius: 5px;
  background: #fcf4f0;
  color: #a85d4f;
  cursor: pointer;
  font-size: 7.5px;
  transition: background 0.18s ease;
}

.clause-risk-link:hover {
  background: #f8e9e2;
}

.clause-card__copy > p {
  margin-top: 7px;
  color: #65716a;
  font-size: 10px;
  line-height: 1.95;
  white-space: pre-line;
}

.clause-pagination {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 14px;
  padding: 11px 14px;
  border: 1px solid var(--line);
  border-radius: 9px;
  background: var(--surface);
}

.clause-pagination > span {
  color: #9da19a;
  font-family: var(--font-mono);
  font-size: 7.5px;
}

/* ---------- glossary ---------- */

.glossary-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20px;
  margin-bottom: 12px;
  padding: 20px 22px;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background:
    radial-gradient(circle at 100% 0, rgba(196, 149, 85, 0.08), transparent 16rem),
    var(--surface);
}

.glossary-head h2 {
  margin-top: 5px;
  color: var(--ink);
  font-family: var(--font-serif);
  font-size: 22px;
  font-weight: 600;
  letter-spacing: -0.025em;
}

.glossary-head p {
  max-width: 700px;
  margin-top: 6px;
  color: var(--ink-muted);
  font-size: 9.5px;
  line-height: 1.8;
}

.glossary-head__count {
  flex: 0 0 auto;
  padding-top: 5px;
  color: #a5a99f;
  font-family: var(--font-mono);
  font-size: 8px;
  white-space: nowrap;
}

.glossary-list {
  display: flex;
  flex-direction: column;
  gap: 9px;
}

.glossary-card {
  display: flex;
  gap: 14px;
  padding: 16px 17px;
  border: 1px solid var(--line);
  border-radius: 11px;
  background: var(--surface);
  transition: border-color 0.18s ease, box-shadow 0.18s ease;
}

.glossary-card:hover {
  border-color: var(--line-strong);
  box-shadow: 0 6px 18px rgba(31, 46, 39, 0.04);
}

.glossary-card__index {
  flex: 0 0 22px;
  padding-top: 4px;
  color: #c1b7a5;
  font-family: var(--font-mono);
  font-size: 8px;
}

.glossary-card__body {
  min-width: 0;
  flex: 1;
}

.glossary-card__top {
  display: flex;
  align-items: center;
  gap: 8px;
}

.glossary-card__top h3 {
  color: var(--ink);
  font-family: var(--font-serif);
  font-size: 18px;
  font-weight: 600;
  line-height: 1.35;
}

.glossary-card__category {
  padding: 1px 6px;
  border: 1px solid #eadfc9;
  border-radius: 5px;
  background: #f7f1e5;
  color: #96825e;
  font-size: 7.5px;
  white-space: nowrap;
}

.glossary-card__explain {
  margin-top: 6px;
  color: #4f5e57;
  font-size: 9.8px;
  line-height: 1.9;
}

.glossary-card__context {
  margin: 9px 0 0;
  padding: 8px 11px;
  border-left: 2px solid #d3b98e;
  background: #fbf8f1;
  color: #7f7b70;
  font-family: var(--font-serif);
  font-size: 9px;
  line-height: 1.75;
}

.glossary-card__meta {
  display: flex;
  align-items: flex-start;
  flex-wrap: wrap;
  gap: 7px 18px;
  margin-top: 9px;
  color: #a0a29a;
  font-size: 8px;
  line-height: 1.65;
}

.glossary-card__location {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: #948c7d;
  white-space: nowrap;
}

/* ---------- method ---------- */

.method-heading {
  padding: 23px 24px;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background:
    radial-gradient(circle at 100% 0, rgba(196, 149, 85, 0.08), transparent 16rem),
    var(--surface);
}

.method-heading h2 {
  margin-top: 6px;
  font-family: var(--font-serif);
  font-size: 23px;
  font-weight: 600;
  letter-spacing: -0.03em;
}

.method-heading p {
  max-width: 700px;
  margin-top: 6px;
  color: var(--ink-muted);
  font-size: 9.5px;
  line-height: 1.8;
}

.method-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 11px;
  margin-top: 11px;
}

.method-card {
  position: relative;
  padding: 19px 19px 15px;
  overflow: hidden;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface);
}

.method-card--wide {
  grid-column: span 2;
}

.method-card__number {
  position: absolute;
  top: 14px;
  right: 15px;
  color: #d4cbbc;
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.05em;
}

.method-card__head {
  display: flex;
  align-items: center;
  gap: 9px;
}

.method-card__icon {
  display: grid;
  width: 30px;
  height: 30px;
  place-items: center;
  border: 1px solid #e8dfce;
  border-radius: 8px;
  background: #f9f5ec;
  color: var(--gold-deep);
  font-size: 14px;
}

.method-card__head h3 {
  color: var(--ink);
  font-size: 11px;
  font-weight: 600;
}

.method-card__head div > span {
  color: #b3ac9e;
  font-family: var(--font-mono);
  font-size: 6px;
  letter-spacing: 0.1em;
}

.method-card > p {
  margin-top: 11px;
  color: #7d8780;
  font-size: 8.5px;
  line-height: 1.8;
}

.method-data {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 3px 12px;
  margin-top: 13px;
  padding-top: 11px;
  border-top: 1px dashed #eee8dc;
}

.method-data--four {
  grid-template-columns: repeat(4, 1fr);
}

.method-data > div {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  padding: 2px 0;
}

.method-data span {
  color: #a5a49b;
  font-size: 7px;
}

.method-data strong {
  overflow: hidden;
  max-width: 64%;
  color: #606b64;
  font-family: var(--font-mono);
  font-size: 7.5px;
  font-weight: 400;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.conflict-panel {
  margin-top: 11px;
  padding: 17px 18px;
  border: 1px solid #ead7bd;
  border-radius: var(--radius-md);
  background: linear-gradient(120deg, #fdf9f1, #fbf6ec);
}

.conflict-panel__head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.conflict-panel__head h3 {
  margin-top: 4px;
  color: #4f3d26;
  font-family: var(--font-serif);
  font-size: 17px;
  font-weight: 600;
}

.conflict-panel__count {
  padding: 2px 8px;
  border: 1px solid #e1c9a6;
  border-radius: 99px;
  color: #9a713c;
  font-family: var(--font-mono);
  font-size: 8px;
  white-space: nowrap;
}

.conflict-panel__intro {
  margin-top: 6px;
  color: #8d7d68;
  font-size: 8.8px;
  line-height: 1.8;
}

.conflict-panel__list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 11px;
}

.conflict-row {
  padding: 11px 12px;
  border: 1px solid #f0e2cf;
  border-radius: 8px;
  background: rgba(255, 253, 248, 0.72);
}

.conflict-row__title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  color: #514a3f;
  font-size: 9.2px;
}

.conflict-row__title span {
  flex: 0 0 auto;
  color: #9d9588;
  font-size: 8px;
}

.conflict-row__levels {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 5px;
  margin-top: 8px;
  color: #9a8d7a;
  font-size: 8px;
}

.conflict-row__levels :deep(.risk-badge) {
  min-height: 19px;
  padding: 1px 6px;
  font-size: 8px;
}

.conflict-row__levels :deep(.el-icon) {
  margin: 0 2px;
  color: #c2b199;
  font-size: 9px;
}

.conflict-row p {
  margin-top: 7px;
  color: #877a69;
  font-size: 8.3px;
  line-height: 1.7;
}

.file-info-card {
  margin-top: 11px;
  overflow: hidden;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface);
}

.file-info-card__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 11px 16px;
  border-bottom: 1px solid var(--line);
  background: #f8f4eb;
}

.file-info-card__head > span:first-child {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: #6d7770;
  font-size: 8.5px;
  font-weight: 550;
}

.file-info-card__type {
  color: #a09a8d;
  font-family: var(--font-mono);
  font-size: 7px;
}

.file-info-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 0;
}

.file-info-grid > div {
  padding: 11px 16px;
  border-right: 1px solid #f0ebe1;
  border-bottom: 1px solid #f0ebe1;
}

.file-info-grid > div:nth-child(3n) {
  border-right: 0;
}

.file-info-grid > div:nth-last-child(-n + 3) {
  border-bottom: 0;
}

.file-info-grid span {
  display: block;
  color: #a6a79f;
  font-size: 7px;
}

.file-info-grid strong {
  display: block;
  overflow: hidden;
  margin-top: 2px;
  color: #58645d;
  font-size: 8.5px;
  font-weight: 400;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.disclaimer-card {
  margin-top: 11px;
  padding: 14px 16px;
  border: 1px solid #e9e1d4;
  border-radius: 9px;
  background: #faf7ef;
}

.disclaimer-card span {
  color: #a39376;
  font-size: 7.5px;
  font-weight: 600;
  letter-spacing: 0.05em;
}

.disclaimer-card p {
  margin-top: 3px;
  color: #918d81;
  font-size: 8px;
  line-height: 1.75;
}

/* ---------- aside ---------- */

.detail-aside {
  position: sticky;
  top: 98px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.report-card {
  position: relative;
  padding: 21px 20px 18px;
  overflow: hidden;
  border-radius: var(--radius-md);
  background:
    radial-gradient(circle at 100% 0, rgba(203, 164, 101, 0.18), transparent 12rem),
    var(--forest);
  color: #f4eee2;
}

.report-card::after {
  position: absolute;
  right: -47px;
  bottom: -58px;
  width: 140px;
  height: 140px;
  border: 1px solid rgba(209, 169, 106, 0.11);
  border-radius: 50%;
  content: "";
}

.report-card__eyebrow {
  display: block;
  color: rgba(211, 174, 112, 0.5);
  font-family: var(--font-mono);
  font-size: 6.5px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.report-sheet {
  position: relative;
  display: flex;
  width: 52px;
  height: 66px;
  flex-direction: column;
  gap: 5px;
  margin-top: 15px;
  padding: 14px 10px;
  border-radius: 3px;
  background: #f3ebdc;
  box-shadow: 0 10px 24px rgba(0, 0, 0, 0.2);
}

.report-sheet__fold {
  position: absolute;
  top: 0;
  right: 0;
  width: 15px;
  height: 15px;
  background: linear-gradient(225deg, #123b32 50%, #ddcfb8 50%);
}

.report-sheet__line {
  display: block;
  height: 2px;
  border-radius: 99px;
  background: #cfc3b0;
}

.report-sheet__line.w80 {
  width: 80%;
}

.report-sheet__line.w60 {
  width: 60%;
}

.report-sheet__seal {
  position: absolute;
  right: 7px;
  bottom: 7px;
  display: grid;
  width: 19px;
  height: 19px;
  place-items: center;
  border: 1px solid rgba(178, 59, 52, 0.3);
  border-radius: 50%;
  color: rgba(178, 59, 52, 0.46);
  font-family: var(--font-serif);
  font-size: 8px;
  transform: rotate(-11deg);
}

.report-card h3 {
  margin-top: 13px;
  font-family: var(--font-serif);
  font-size: 18px;
  font-weight: 500;
}

.report-card > p {
  margin-top: 4px;
  color: rgba(244, 238, 226, 0.4);
  font-size: 8px;
  line-height: 1.7;
}

.report-download {
  position: relative;
  z-index: 1;
  display: flex;
  width: 100%;
  min-height: 37px;
  align-items: center;
  justify-content: center;
  gap: 6px;
  margin-top: 15px;
  border: 1px solid rgba(255, 255, 255, 0.48);
  border-radius: 7px;
  background: #f4ebdb;
  color: #173a30;
  cursor: pointer;
  font-size: 9.5px;
  font-weight: 600;
  transition: background 0.18s ease, transform 0.18s ease;
}

.report-download:hover:not(:disabled) {
  background: #fbf4e8;
  transform: translateY(-1px);
}

.report-download:disabled {
  cursor: not-allowed;
  opacity: 0.44;
}

.report-card__note {
  position: relative;
  z-index: 1;
  display: block;
  margin-top: 10px;
  color: rgba(244, 238, 226, 0.24);
  font-size: 6.5px;
  line-height: 1.6;
  text-align: center;
}

.aside-card {
  padding: 17px 17px 14px;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface);
}

.aside-card__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 11px;
}

.aside-card__head h3 {
  color: var(--ink);
  font-family: var(--font-serif);
  font-size: 14px;
  font-weight: 600;
}

.aside-card__head > span {
  color: #a4a89f;
  font-family: var(--font-mono);
  font-size: 7.5px;
}

.risk-stackbar {
  display: flex;
  height: 5px;
  overflow: hidden;
  border-radius: 99px;
  background: #f0ebe1;
}

.risk-stackbar span {
  height: 100%;
}

.risk-stackbar .high {
  background: var(--danger);
}

.risk-stackbar .medium {
  background: #c18b45;
}

.risk-stackbar .low {
  background: var(--success);
}

.risk-stack-legend {
  display: flex;
  align-items: center;
  gap: 11px;
  margin-top: 8px;
}

.risk-stack-legend > span {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  color: #9da19a;
  font-size: 7px;
}

.risk-stack-legend i {
  width: 4px;
  height: 4px;
  border-radius: 50%;
}

.risk-stack-legend i.high {
  background: var(--danger);
}

.risk-stack-legend i.medium {
  background: #c18b45;
}

.risk-stack-legend i.low {
  background: var(--success);
}

.risk-stack-legend strong {
  color: #6b746e;
  font-family: var(--font-mono);
  font-size: 7px;
  font-weight: 500;
}

.category-breakdown {
  margin-top: 13px;
  padding-top: 11px;
  border-top: 1px dashed #eee8dc;
}

.category-breakdown__label {
  display: block;
  margin-bottom: 6px;
  color: #aaa9a0;
  font-size: 7px;
}

.category-breakdown__row {
  display: flex;
  align-items: center;
  gap: 7px;
  padding: 4px 0;
}

.category-breakdown__row > span:first-child {
  width: 80px;
  overflow: hidden;
  color: #7c857e;
  font-size: 7.5px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.category-breakdown__track {
  height: 3px;
  flex: 1;
  overflow: hidden;
  border-radius: 99px;
  background: #f1ece2;
}

.category-breakdown__track i {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: #a38c67;
}

.category-breakdown__row strong {
  width: 12px;
  color: #8d948d;
  font-family: var(--font-mono);
  font-size: 7px;
  font-weight: 400;
  text-align: right;
}

.aside-card--engine .engine-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 8px;
  padding: 5px 0;
  border-bottom: 1px dashed #f0ebe1;
}

.aside-card--engine .engine-row:last-of-type {
  border-bottom: 0;
}

.engine-row span {
  flex: 0 0 auto;
  color: #a3a59d;
  font-size: 7.5px;
}

.engine-row strong {
  overflow: hidden;
  color: #69736c;
  font-size: 7.5px;
  font-weight: 400;
  text-align: right;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.engine-dot {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  color: var(--success) !important;
  font-family: var(--font-sans) !important;
}

.engine-dot i {
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: var(--success);
}

.engine-warning {
  display: flex;
  align-items: flex-start;
  gap: 4px;
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px solid #f0ebe1;
  color: #a66b55;
  font-size: 7px;
  line-height: 1.6;
}

.aside-tip {
  display: flex;
  gap: 8px;
  padding: 12px 13px;
  border: 1px solid #e9e2d5;
  border-radius: 9px;
  background: rgba(250, 247, 239, 0.72);
}

.aside-tip__mark {
  display: grid;
  width: 17px;
  height: 17px;
  flex: 0 0 17px;
  place-items: center;
  border: 1px solid #d7c6a8;
  border-radius: 50%;
  color: #a0845a;
  font-family: var(--font-serif);
  font-size: 9px;
}

.aside-tip p {
  color: #9a978b;
  font-size: 7px;
  line-height: 1.7;
}

@media (max-width: 1200px) {
  .verdict-card {
    grid-template-columns: 140px minmax(0, 1fr);
    gap: 23px;
  }

  .verdict-counts {
    grid-column: span 2;
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 13px;
    padding: 14px 0 0;
    border-top: 1px solid #eee8dc;
    border-left: 0;
  }

  .verdict-count {
    grid-template-columns: 1fr auto;
    padding: 0;
    border: 0;
  }

  .verdict-count small {
    display: none;
  }

  .detail-grid {
    grid-template-columns: minmax(0, 1.55fr) minmax(265px, 0.7fr);
  }
}

@media (max-width: 1000px) {
  .processing-card {
    grid-template-columns: 1fr;
  }

  .processing-copy {
    padding: 36px 32px;
  }

  .processing-visual {
    min-height: 350px;
  }

  .processing-sheet {
    transform: rotate(-2deg) scale(0.9);
  }

  .detail-grid {
    grid-template-columns: 1fr;
  }

  .detail-aside {
    position: static;
    display: grid;
    grid-template-columns: 1fr 1fr;
  }

  .report-card {
    grid-row: span 2;
  }

  .aside-tip {
    grid-column: span 2;
  }
}

@media (max-width: 760px) {
  .review-header {
    align-items: flex-start;
    flex-direction: column;
    gap: 13px;
  }

  .review-header__actions {
    width: 100%;
  }

  .review-header__actions .primary-action,
  .review-header__actions .outline-action {
    flex: 1;
    justify-content: center;
  }

  .review-header__meta {
    gap: 5px;
    font-size: 7.5px;
  }

  .processing-copy {
    padding: 28px 21px;
  }

  .processing-copy h1 {
    font-size: 32px;
  }

  .processing-progress__number strong {
    font-size: 45px;
  }

  .processing-steps {
    grid-template-columns: 1fr;
    gap: 10px;
    margin-top: 22px;
  }

  .processing-visual {
    min-height: 300px;
  }

  .processing-sheet {
    width: 215px;
    height: 280px;
    transform: rotate(-2deg) scale(0.9);
  }

  .processing-orbit--one {
    width: 300px;
    height: 300px;
  }

  .processing-orbit--two {
    width: 355px;
    height: 355px;
  }

  .processing-chip--a {
    top: 11%;
    right: 4%;
  }

  .processing-chip--b {
    bottom: 10%;
    left: 4%;
  }

  .processing-foot {
    align-items: flex-start;
    flex-direction: column;
    gap: 4px;
  }

  .failed-card {
    grid-template-columns: 1fr;
  }

  .failed-card__visual {
    min-height: 200px;
  }

  .failed-card__copy {
    padding: 28px 21px;
  }

  .failed-card__copy h1 {
    font-size: 28px;
  }

  .verdict-card {
    grid-template-columns: 1fr;
    gap: 19px;
    padding: 20px;
  }

  .verdict-score {
    flex-direction: row;
    align-items: center;
    gap: 13px;
  }

  .verdict-score__ring {
    width: 94px;
    height: 94px;
  }

  .verdict-score__inner {
    width: 80px;
    height: 80px;
  }

  .verdict-score__inner strong {
    font-size: 30px;
  }

  .verdict-score__caption {
    display: none;
  }

  .verdict-copy h2 {
    font-size: 21px;
  }

  .verdict-counts {
    grid-column: auto;
    gap: 8px;
    padding-top: 13px;
  }

  .verdict-count > strong {
    font-size: 21px;
  }

  .verdict-count > span {
    font-size: 7.5px;
  }

  .content-tabs {
    overflow-x: auto;
  }

  .content-tabs > button {
    padding: 0 12px;
    white-space: nowrap;
  }

  .content-tabs__meta {
    display: none;
  }

  .risk-toolbar {
    align-items: stretch;
    flex-direction: column;
    gap: 8px;
  }

  .severity-filter {
    overflow-x: auto;
  }

  .severity-filter button {
    white-space: nowrap;
  }

  .risk-toolbar__right {
    flex-wrap: wrap;
  }

  .risk-toolbar__right :deep(.el-input) {
    flex: 1;
    width: auto;
  }

  .category-select {
    width: 120px;
  }

  .risk-list__hint {
    display: none;
  }

  .clause-head {
    flex-direction: column;
    gap: 6px;
    padding: 15px;
  }

  .clause-card {
    gap: 8px;
    padding: 14px 13px;
  }

  .clause-card__top {
    align-items: flex-start;
    flex-direction: column;
    gap: 5px;
  }

  .clause-card__copy > p {
    font-size: 9.5px;
  }

  .method-grid {
    grid-template-columns: 1fr;
  }

  .method-card--wide {
    grid-column: auto;
  }

  .method-data--four {
    grid-template-columns: 1fr 1fr;
  }

  .file-info-grid {
    grid-template-columns: 1fr 1fr;
  }

  .file-info-grid > div:nth-child(3n) {
    border-right: 1px solid #f0ebe1;
  }

  .file-info-grid > div:nth-child(2n) {
    border-right: 0;
  }

  .file-info-grid > div:nth-last-child(-n + 3) {
    border-bottom: 1px solid #f0ebe1;
  }

  .file-info-grid > div:nth-last-child(-n + 2) {
    border-bottom: 0;
  }

  .detail-aside {
    display: flex;
  }

  .report-card {
    grid-row: auto;
  }

  .aside-tip {
    grid-column: auto;
  }

  .detail-skeleton__grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .glossary-head {
    flex-direction: column;
    padding: 16px;
  }

  .glossary-head h2 {
    font-size: 20px;
  }

  .glossary-head__count {
    padding-top: 0;
  }

  .glossary-card {
    gap: 8px;
    padding: 13px;
  }

  .glossary-card__index {
    display: none;
  }

  .glossary-card__top {
    align-items: flex-start;
    flex-direction: column;
    gap: 4px;
  }

  .glossary-card__top h3 {
    font-size: 16px;
  }

  .conflict-panel {
    padding: 14px;
  }

  .conflict-row__title {
    align-items: flex-start;
    flex-direction: column;
    gap: 2px;
  }

  .conflict-row__levels {
    gap: 4px;
  }
}
</style>
