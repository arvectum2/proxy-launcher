package ru.arvectum.proxylauncher

import android.Manifest
import android.app.Activity
import android.app.AlertDialog
import android.app.Dialog
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.PackageManager
import android.content.res.ColorStateList
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.ColorDrawable
import android.graphics.drawable.GradientDrawable
import android.graphics.drawable.RippleDrawable
import android.net.VpnService
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.text.InputType
import android.text.TextUtils
import android.util.TypedValue
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.ViewGroup
import android.view.WindowManager
import android.widget.AdapterView
import android.widget.ArrayAdapter
import android.widget.Button
import android.widget.CheckBox
import android.widget.EditText
import android.widget.FrameLayout
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.PopupWindow
import android.widget.ProgressBar
import android.widget.RadioButton
import android.widget.ScrollView
import android.widget.Spinner
import android.widget.TextView
import androidx.core.content.ContextCompat
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.UUID
import ru.arvectum.proxylauncher.model.PrimaryRestorePolicy
import ru.arvectum.proxylauncher.model.ProxyHealthStatus
import ru.arvectum.proxylauncher.model.ProxyProfile
import ru.arvectum.proxylauncher.model.ProxyImport
import ru.arvectum.proxylauncher.model.ProxyBatchImport
import ru.arvectum.proxylauncher.model.ProxyStructuredImport
import ru.arvectum.proxylauncher.model.ProxySubscriptionImport
import ru.arvectum.proxylauncher.importing.ProxySubscriptionFetch
import ru.arvectum.proxylauncher.model.ImportedProxy
import ru.arvectum.proxylauncher.model.ProxyQrExport
import ru.arvectum.proxylauncher.importing.ProxyQrImageReader
import ru.arvectum.proxylauncher.importing.ProxyQrCameraDialog
import ru.arvectum.proxylauncher.importing.ProxyQrShareProvider
import ru.arvectum.proxylauncher.model.ProxyType
import ru.arvectum.proxylauncher.routing.SiteExclusionPolicy
import ru.arvectum.proxylauncher.storage.PoolUiStateStore
import ru.arvectum.proxylauncher.storage.SecureProfileStore
import ru.arvectum.proxylauncher.storage.SecureSubscriptionStore
import ru.arvectum.proxylauncher.model.SavedSubscription
import ru.arvectum.proxylauncher.model.SavedSubscriptionReview
import ru.arvectum.proxylauncher.ui.ProfileActionMetrics
import ru.arvectum.proxylauncher.ui.ResponsiveUiPolicy
import ru.arvectum.proxylauncher.ui.ManagedSubscriptionActivation
import ru.arvectum.proxylauncher.ui.ManagedSubscriptionController
import ru.arvectum.proxylauncher.storage.ManagedRecoveryRequiredException
import ru.arvectum.proxylauncher.storage.ProfileAuthorityBusyException
import ru.arvectum.proxylauncher.tunnel.ProxyProtocolProbe
import ru.arvectum.proxylauncher.tunnel.ProxyVpnService
import ru.arvectum.proxylauncher.tunnel.TunnelResumeAction
import ru.arvectum.proxylauncher.tunnel.TunnelResumePolicy
import ru.arvectum.proxylauncher.tunnel.TunnelResumeStatePolicy

class MainActivity : Activity() {
    private lateinit var profileSelectorShell: LinearLayout
    private lateinit var profileSelectionText: TextView
    private lateinit var newProfileButton: TextView
    private lateinit var editProfileButton: TextView
    private lateinit var connectButton: Button
    private lateinit var connectionDetail: TextView
    private lateinit var homeProfileText: TextView
    private lateinit var activityStateText: TextView
    private lateinit var contentHost: FrameLayout
    private val destinationViews = linkedMapOf<Destination, View>()
    private val navigationButtons = linkedMapOf<Destination, TextView>()
    private var currentDestination = Destination.HOME
    private lateinit var store: SecureProfileStore
    private lateinit var subscriptionStore: SecureSubscriptionStore
    private var subscriptionReviewDialog: AlertDialog? = null
    private val managedSubscriptions by lazy {
        if (!ManagedSubscriptionActivation.ENABLED) null else ManagedSubscriptionController(
            this,store,subscriptionStore,{ currentProfileId },{ cameraUiResumed && canBatchImport() },
            { cameraUiResumed && canRecoveryReview() },::showManagedResult)
    }
    private fun canRecoveryReview():Boolean = !isFinishing && !isDestroyed && !switchInProgress &&
        currentState in setOf(ProxyVpnService.STATE_DISCONNECTED,ProxyVpnService.STATE_ERROR) &&
        poolUiStore.getTunnelState(ProxyVpnService.STATE_DISCONNECTED) in setOf(ProxyVpnService.STATE_DISCONNECTED,ProxyVpnService.STATE_ERROR) &&
        subscriptionFetch == null && !batchFileReadInProgress && !batchFilePending && !qrImagePending &&
        !qrCameraPermissionPending && qrCameraPermissionOutcome == null && qrCameraDialog == null && store.requiresManagedRecovery()
    private fun syncManagedSession() {
        val managed=managedSubscriptions ?: return
        managed.update(cameraUiResumed,(!switchInProgress &&
            currentState == ProxyVpnService.STATE_DISCONNECTED &&
            poolUiStore.getTunnelState(ProxyVpnService.STATE_DISCONNECTED) == ProxyVpnService.STATE_DISCONNECTED) || canRecoveryReview(),
            currentSelectionKey() + ":" + currentProfileId.orEmpty())
        if(managedFetchRequest?.let { !managed.isCurrent(it) } == true) cancelSubscription()
    }
    private fun showManagedResult(message:Int) {
        if (isFinishing || isDestroyed || !cameraUiResumed) return
        refreshProfileChoices(currentSelectionKey())
        AlertDialog.Builder(this).setMessage(message).setPositiveButton(android.R.string.ok,null).show()
    }
    private fun storageError(error:Throwable,fallback:Int):Int =
        when(error) {
            is ManagedRecoveryRequiredException -> R.string.managed_recovery_required
            is ProfileAuthorityBusyException -> R.string.managed_busy
            else -> fallback
        }

    private lateinit var poolUiStore: PoolUiStateStore

    private val mainHandler = Handler(Looper.getMainLooper())
    private var currentState = ProxyVpnService.STATE_DISCONNECTED
    private var currentProfileId: String? = null
    private var profileChoices: List<ProfileChoice> = emptyList()
    private var pendingSwitchChoice: ProfileChoice? = null
    private var pendingSwitchDetail: String? = null
    private var switchInProgress = false
    private var profilePopup: PopupWindow? = null
    private var appExclusionLoadingDialog: AlertDialog? = null
    @Volatile private var healthScanInProgress = false
    private var batchImportGeneration = 0
    private var batchFilePending = false
    private var qrImagePending = false
    private var batchFileReadInProgress = false
    private var subscriptionFetch: ProxySubscriptionFetch? = null
    private var managedFetchRequest: ManagedSubscriptionController.Request? = null
    private var subscriptionDialog: AlertDialog? = null
    private var subscriptionProgress: AlertDialog? = null
    private lateinit var subscriptionButton: Button
    private lateinit var batchImportButton: Button
    private lateinit var qrImportButton: Button
    private lateinit var qrExportButton: Button
    private var qrExportDialog: AlertDialog? = null
    private lateinit var qrCameraButton: Button
    private var qrCameraDialog: ProxyQrCameraDialog? = null
    private var qrCameraPermissionPending = false
    private var qrCameraPermissionOutcome: Boolean? = null
    private var cameraUiResumed = false

    private val proxyTypes = listOf(
        ProxyType.AUTO,
        ProxyType.HTTP,
        ProxyType.SOCKS5,
        ProxyType.HTTPS,
    )

    private val stateReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            when (intent?.action) {
                ProxyVpnService.ACTION_POOL_UPDATE -> {
                    val reopenMenu = profilePopup?.isShowing == true
                    if (reopenMenu) profilePopup?.dismiss()
                    refreshProfileChoices(currentSelectionKey())
                    if (reopenMenu) mainHandler.post { showProfileMenu() }
                }
                ProxyVpnService.ACTION_STATE -> {
                    val state = intent.getStringExtra(ProxyVpnService.EXTRA_STATE)
                        ?: ProxyVpnService.STATE_DISCONNECTED
                    val detail = intent.getStringExtra(ProxyVpnService.EXTRA_DETAIL)
                    renderState(state, detail)
                    handlePendingSwitchState(state, detail)
                }
            }
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        store = SecureProfileStore(this)
        subscriptionStore = SecureSubscriptionStore(this)
        poolUiStore = PoolUiStateStore(this)

        window.statusBarColor = NAVY
        window.navigationBarColor = NAVY
        window.decorView.systemUiVisibility = 0

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(NAVY)
            setPadding(dp(18), dp(14), dp(18), dp(18))
        }

        root.addView(buildHeader())

        contentHost = FrameLayout(this)
        destinationViews[Destination.HOME] = buildHomeScreen()
        destinationViews[Destination.PROFILES] = buildProfilesScreen()
        destinationViews[Destination.ACTIVITY] = buildActivityScreen()
        destinationViews[Destination.SETTINGS] = buildSettingsScreen()
        destinationViews.values.forEach { screen ->
            contentHost.addView(
                screen,
                FrameLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.MATCH_PARENT,
                ),
            )
        }
        root.addView(
            contentHost,
            LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                0,
                1f,
            ),
        )
        root.addView(buildNavigationBar())

        setContentView(root)
        showDestination(Destination.HOME)

        refreshProfileChoices(currentSelectionKey())
        renderState(
            poolUiStore.getTunnelState(ProxyVpnService.STATE_DISCONNECTED),
            poolUiStore.getTunnelDetail(),
        )
    }

    override fun onResume() {
        super.onResume()
        cameraUiResumed = true
        reconcileTunnelAfterResume()
        updateProfileControls()
        consumeCameraPermission()
    }

    override fun onStart() {
        super.onStart()
        val filter = IntentFilter(ProxyVpnService.ACTION_STATE).apply {
            addAction(ProxyVpnService.ACTION_POOL_UPDATE)
        }
        ContextCompat.registerReceiver(
            this,
            stateReceiver,
            filter,
            ProxyVpnService.INTERNAL_BROADCAST_PERMISSION,
            null,
            ContextCompat.RECEIVER_NOT_EXPORTED,
        )
        startProfileHealthScan()
    }

    override fun onPause() {
        cameraUiResumed = false
        cancelSubscription()
        qrCameraDialog?.close()
        qrExportDialog?.dismiss()
        qrExportDialog = null
        super.onPause()
    }

    override fun onStop() {
        managedSubscriptions?.invalidate()
        qrCameraPermissionPending = false
        qrCameraPermissionOutcome = null
        runCatching { unregisterReceiver(stateReceiver) }
        profilePopup?.dismiss()
        profilePopup = null
        appExclusionLoadingDialog?.dismiss()
        appExclusionLoadingDialog = null
        super.onStop()
    }

    private fun buildHomeScreen(): View =
        LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setPadding(dp(2), dp(10), dp(2), dp(12))

            addView(screenTitle(getString(R.string.apl_connection_828dd), getString(R.string.apl_apl_status_and_active_profile_ef65f)))

            connectButton = buildPowerButton()
            addView(
                connectButton,
                LinearLayout.LayoutParams(dp(powerDiameterDp()), dp(powerDiameterDp())).apply {
                    gravity = Gravity.CENTER_HORIZONTAL
                    topMargin = dp(16)
                },
            )

            connectionDetail = TextView(this@MainActivity).apply {
                textSize = 14f
                setTextColor(SOFT_GRAY)
                gravity = Gravity.CENTER
                maxLines = 2
                ellipsize = TextUtils.TruncateAt.END
                setPadding(dp(14), dp(14), dp(14), 0)
            }
            addView(connectionDetail)

            homeProfileText = TextView(this@MainActivity).apply {
                text = getString(R.string.apl_profile_cc3f0)
                textSize = 15f
                setTypeface(typeface, Typeface.BOLD)
                setTextColor(WHITE)
                gravity = Gravity.CENTER_VERTICAL
                setPadding(dp(14), 0, dp(14), 0)
                background = roundedSurface(GRAPHITE, MINT, 14f)
            }
            addView(
                homeProfileText,
                LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(52)).apply {
                    topMargin = dp(18)
                },
            )

            addView(
                brandSmallButton(getString(R.string.apl_manage_profiles_ec69b), ButtonTone.GHOST).apply {
                    setOnClickListener { showDestination(Destination.PROFILES) }
                },
                LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(48)).apply {
                    topMargin = dp(8)
                },
            )
        }

    private fun buildProfilesScreen(): View =
        ScrollView(this).apply {
            isFillViewport = true
            addView(
                LinearLayout(this@MainActivity).apply {
                    orientation = LinearLayout.VERTICAL
                    setPadding(0, dp(10), 0, dp(12))
                    addView(screenTitle(getString(R.string.apl_profiles_30c61), getString(R.string.apl_select_add_and_prioritize_proxi_43980)))
                    addView(
                        buildProfilePanel(),
                        LinearLayout.LayoutParams(
                            ViewGroup.LayoutParams.MATCH_PARENT,
                            ViewGroup.LayoutParams.WRAP_CONTENT,
                        ).apply { topMargin = dp(12) },
                    )
                },
            )
        }

    private fun buildActivityScreen(): View =
        ScrollView(this).apply {
            isFillViewport = true
            addView(
                LinearLayout(this@MainActivity).apply {
                    orientation = LinearLayout.VERTICAL
                    setPadding(0, dp(10), 0, dp(12))
                    addView(screenTitle(getString(R.string.apl_activity_85f08), getString(R.string.apl_connection_status_and_recent_ac_019e8)))
                    activityStateText = TextView(this@MainActivity).apply {
                        text = getString(R.string.apl_disconnected_3e958)
                        textSize = 14f
                        setTextColor(SOFT_GRAY)
                        setPadding(dp(14), dp(14), dp(14), dp(14))
                        background = roundedSurface(GRAPHITE, null, 14f)
                    }
                    addView(
                        activityStateText,
                        LinearLayout.LayoutParams(
                            ViewGroup.LayoutParams.MATCH_PARENT,
                            ViewGroup.LayoutParams.WRAP_CONTENT,
                        ).apply { topMargin = dp(12) },
                    )
                    addView(
                        brandSmallButton(getString(R.string.apl_open_magazine_9ebce), ButtonTone.GHOST).apply {
                            setOnClickListener { showPoolEventsDialog() }
                        },
                        LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(48)).apply {
                            topMargin = dp(10)
                        },
                    )
                },
            )
        }

    private fun buildSettingsScreen(): View =
        ScrollView(this).apply {
            isFillViewport = true
            addView(
                LinearLayout(this@MainActivity).apply {
                    orientation = LinearLayout.VERTICAL
                    setPadding(0, dp(10), 0, dp(12))
                    addView(screenTitle(getString(R.string.apl_settings_985b5), getString(R.string.apl_routing_and_apl_behavior_2e5e0)))
                    addView(settingsDestinationButton(getString(R.string.apl_website_exclusions_bd616)) { showSiteExclusionsDialog() })
                    addView(settingsDestinationButton(getString(R.string.apl_app_exclusions_7910b)) { showAppExclusionsDialog() })
                    addView(settingsDestinationButton(getString(R.string.apl_auto_settings_b61a2)) { showAutoSettingsDialog() })
                    addView(
                        TextView(this@MainActivity).apply {
                            text = getString(R.string.apl_advanced_actions_are_separate_f_a86aa)
                            textSize = 12f
                            setTextColor(SOFT_GRAY)
                            setPadding(dp(2), dp(14), dp(2), 0)
                        },
                    )
                },
            )
        }

    private fun screenTitle(title: String, subtitle: String): View =
        LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            addView(
                TextView(this@MainActivity).apply {
                    text = title
                    textSize = 20f
                    setTypeface(typeface, Typeface.BOLD)
                    setTextColor(WHITE)
                },
            )
            addView(
                TextView(this@MainActivity).apply {
                    text = subtitle
                    textSize = 13f
                    setTextColor(SOFT_GRAY)
                    setPadding(0, dp(3), 0, 0)
                },
            )
        }

    private fun settingsDestinationButton(label: String, action: () -> Unit): View =
        brandSmallButton(label, ButtonTone.GHOST).apply {
            setOnClickListener { action() }
            gravity = Gravity.CENTER_VERTICAL
        }.also {
            it.layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                dp(50),
            ).apply { topMargin = dp(10) }
        }

    private fun showDestination(destination: Destination) {
        if(managedSubscriptions!=null) cancelSubscription()
        currentDestination = destination
        destinationViews.forEach { (key, view) ->
            view.visibility = if (key == destination) View.VISIBLE else View.GONE
        }
        navigationButtons.forEach { (key, button) ->
            val selected = key == destination
            button.setTypeface(button.typeface, if (selected) Typeface.BOLD else Typeface.NORMAL)
            button.setTextColor(if (selected) NAVY else MINT_LIGHT)
            button.background = roundedRipple(
                if (selected) MINT else GRAPHITE,
                MINT_RIPPLE,
                12f,
                if (selected) null else SOFT_GRAY,
            )
        }
        if (destination == Destination.ACTIVITY && ::activityStateText.isInitialized) {
            activityStateText.text = compactConnectionDetail(currentState, poolUiStore.getTunnelDetail())
        }
    }

    private fun buildNavigationBar(): View {
        val bar = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER
            setPadding(0, dp(10), 0, 0)
        }
        fun destination(item: Destination, label: String, weight: Float = 1f): TextView =
            TextView(this).apply {
                text = label
                textSize = 12f
                gravity = Gravity.CENTER
                maxLines = 1
                ellipsize = TextUtils.TruncateAt.END
                setAutoSizeTextTypeUniformWithConfiguration(
                    10, 12, 1, TypedValue.COMPLEX_UNIT_SP,
                )
                minWidth = 0
                minHeight = dp(48)
                setPadding(dp(4), dp(8), dp(4), dp(8))
                isClickable = true
                isFocusable = true
                contentDescription = label
                setOnClickListener { showDestination(item) }
                navigationButtons[item] = this
            }.also {
                bar.addView(
                    it,
                    LinearLayout.LayoutParams(0, dp(48), weight).apply {
                        if (bar.childCount > 1) leftMargin = dp(6)
                    },
                )
            }

        destination(Destination.HOME, getString(R.string.apl_home_d328e))
        destination(Destination.PROFILES, getString(R.string.apl_profiles_30c61))
        destination(Destination.ACTIVITY, getString(R.string.apl_activity_85f08), 1.15f)
        destination(Destination.SETTINGS, getString(R.string.apl_settings_985b5), 1.15f)
        return bar
    }

    private fun showSettingsHubDialog() {
        val labels = arrayOf(getString(R.string.apl_website_exclusions_bd616), getString(R.string.apl_app_exclusions_7910b), getString(R.string.apl_auto_settings_b61a2))
        AlertDialog.Builder(this)
            .setTitle(getString(R.string.apl_settings_985b5))
            .setItems(labels) { _, which ->
                when (which) {
                    0 -> showSiteExclusionsDialog()
                    1 -> showAppExclusionsDialog()
                    2 -> showAutoSettingsDialog()
                }
            }
            .setNegativeButton(getString(R.string.apl_close_a7a40), null)
            .show()
    }

    private fun showAutoSettingsDialog() {
        val checked = store.getRestorePolicy() == PrimaryRestorePolicy.RETURN_TO_PRIMARY
        AlertDialog.Builder(this)
            .setTitle(getString(R.string.apl_auto_settings_b61a2))
            .setMultiChoiceItems(
                arrayOf(getString(R.string.apl_revert_to_priority_proxy_after_d9b06)),
                booleanArrayOf(checked),
            ) { dialog, _, enabled ->
                runCatching {
                    store.setRestorePolicy(
                        if (enabled) PrimaryRestorePolicy.RETURN_TO_PRIMARY
                        else PrimaryRestorePolicy.STAY_ON_CURRENT,
                    )
                }.onFailure { if(it is ManagedRecoveryRequiredException || it is ProfileAuthorityBusyException) showManagedResult(storageError(it,R.string.managed_unavailable)) }
                dialog.dismiss()
            }
            .setNegativeButton(getString(R.string.apl_close_a7a40), null)
            .show()
    }

    private fun buildHeader(): View =
        LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(4), dp(4), dp(4), dp(8))

            val titleRow = LinearLayout(this@MainActivity).apply {
                orientation = LinearLayout.HORIZONTAL
                gravity = Gravity.BOTTOM
            }

            titleRow.addView(
                ImageView(this@MainActivity).apply {
                    setImageResource(R.drawable.arvectum_mark)
                    adjustViewBounds = true
                    scaleType = ImageView.ScaleType.FIT_CENTER
                    contentDescription = "Arvectum"
                },
                LinearLayout.LayoutParams(dp(34), dp(23)),
            )

            titleRow.addView(
                TextView(this@MainActivity).apply {
                    text = getString(R.string.app_title)
                    textSize = 18f
                    setTextColor(MINT)
                    typeface = Typeface.create("sans-serif", Typeface.BOLD)
                    setSingleLine(true)
                    includeFontPadding = false
                    setAutoSizeTextTypeUniformWithConfiguration(
                        15,
                        18,
                        1,
                        TypedValue.COMPLEX_UNIT_SP,
                    )
                    setPadding(dp(7), 0, dp(8), 0)
                    gravity = Gravity.BOTTOM
                },
                LinearLayout.LayoutParams(
                    0,
                    ViewGroup.LayoutParams.WRAP_CONTENT,
                    1f,
                ),
            )

            titleRow.addView(
                TextView(this@MainActivity).apply {
                    text = currentVersionName()
                    textSize = 11.5f
                    setTextColor(MINT_LIGHT)
                    alpha = 0.72f
                    includeFontPadding = false
                    gravity = Gravity.BOTTOM or Gravity.END
                },
                LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.WRAP_CONTENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT,
                ),
            )

            addView(titleRow)
        }

    private fun buildPowerButton(): Button =
        Button(this).apply {
            isAllCaps = false
            text = getString(R.string.apl_connect_36b4c)
            textSize = 21f
            setTypeface(typeface, Typeface.BOLD)
            gravity = Gravity.CENTER
            setSingleLine(true)
            maxLines = 1
            includeFontPadding = false
            setAutoSizeTextTypeUniformWithConfiguration(
                14,
                21,
                1,
                TypedValue.COMPLEX_UNIT_SP,
            )
            minWidth = 0
            minHeight = 0
            setPadding(dp(8), dp(12), dp(8), dp(12))
            elevation = dp(9).toFloat()
            background = powerRipple(GRAPHITE, SOFT_GRAY, MINT)
            setTextColor(WHITE)
            contentDescription = getString(R.string.apl_connect_36b4c)
            setOnClickListener {
                when (currentState) {
                    ProxyVpnService.STATE_CONNECTED,
                    ProxyVpnService.STATE_CONNECTING -> disconnectVpn()
                    ProxyVpnService.STATE_DISCONNECTING -> Unit
                    else -> saveSelectionAndRequestVpnPermission()
                }
            }
            setOnTouchListener { view, event ->
                when (event.actionMasked) {
                    MotionEvent.ACTION_DOWN -> {
                        view.animate()
                            .scaleX(0.965f)
                            .scaleY(0.965f)
                            .setDuration(70L)
                            .start()
                    }
                    MotionEvent.ACTION_UP -> {
                        view.animate()
                            .scaleX(1f)
                            .scaleY(1f)
                            .setDuration(120L)
                            .start()
                        view.performClick()
                    }
                    MotionEvent.ACTION_CANCEL -> {
                        view.animate()
                            .scaleX(1f)
                            .scaleY(1f)
                            .setDuration(120L)
                            .start()
                    }
                }
                true
            }
        }

    private fun buildProfilePanel(): View {
        val actionMetrics = ResponsiveUiPolicy.profileActionMetrics(
            screenWidthDp = resources.configuration.screenWidthDp,
            screenHeightDp = resources.configuration.screenHeightDp,
            fontScale = resources.configuration.fontScale,
        )
        val panel = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(
                dp(actionMetrics.panelHorizontalPaddingDp),
                dp(14),
                dp(actionMetrics.panelHorizontalPaddingDp),
                dp(14),
            )
            background = roundedSurface(GRAPHITE, null, 22f)
            elevation = dp(4).toFloat()
            clipChildren = false
            clipToPadding = false
        }

        panel.addView(TextView(this).apply {
            text = getString(R.string.apl_proxy_a5677)
            textSize = 13f
            setTextColor(MINT_LIGHT)
            setTypeface(typeface, Typeface.BOLD)
            setPadding(dp(2), 0, 0, dp(7))
        })

        profileSelectorShell = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(dp(15), 0, dp(13), 0)
            background = roundedRipple(NAVY, MINT_RIPPLE, 14f, SOFT_GRAY)
            isClickable = true
            isFocusable = true
            contentDescription = getString(R.string.apl_select_a_proxy_43c2e)
            setOnClickListener {
                if (isEnabled) showProfileMenu()
            }
        }
        profileSelectionText = TextView(this).apply {
            textSize = 17f
            setTextColor(WHITE)
            maxLines = 1
            ellipsize = TextUtils.TruncateAt.END
        }
        profileSelectorShell.addView(
            profileSelectionText,
            LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f),
        )
        profileSelectorShell.addView(TextView(this).apply {
            text = "⌄"
            textSize = 25f
            setTextColor(MINT)
            gravity = Gravity.CENTER
            setPadding(dp(12), 0, 0, dp(3))
        })
        panel.addView(
            profileSelectorShell,
            LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                dp(56),
            ),
        )

        val actions = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER
            setPadding(
                0,
                dp(actionMetrics.rowTopPaddingDp),
                0,
                dp(actionMetrics.rowBottomPaddingDp),
            )
            clipChildren = false
            clipToPadding = false
        }
        newProfileButton = profilePanelAction(
            text = getString(R.string.apl_new_4460b),
            tone = ButtonTone.MINT,
            metrics = actionMetrics,
        ).apply {
            setOnClickListener { showProfileEditor(null) }
        }
        editProfileButton = profilePanelAction(
            text = getString(R.string.apl_edit_b8b15),
            tone = ButtonTone.GHOST,
            metrics = actionMetrics,
        ).apply {
            setOnClickListener {
                currentProfileId?.let(::showProfileEditor)
            }
        }
        actions.addView(
            newProfileButton,
            LinearLayout.LayoutParams(0, dp(actionMetrics.actionHeightDp), 1f),
        )
        actions.addView(
            editProfileButton,
            LinearLayout.LayoutParams(0, dp(actionMetrics.actionHeightDp), 1f).apply {
                leftMargin = dp(actionMetrics.gapDp)
            },
        )
        panel.addView(
            actions,
            LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT,
            ),
        )

        batchImportButton = brandSmallButton(getString(R.string.apl_import_proxy_link) + " · TXT/CSV", ButtonTone.GHOST).apply {
            setOnClickListener { showBatchImport() }
        }
        qrImportButton = brandSmallButton(getString(R.string.apl_import_proxy_link) + " · QR", ButtonTone.GHOST).apply {
            setOnClickListener { chooseQrImage() }
        }
        panel.addView(LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            addView(batchImportButton, LinearLayout.LayoutParams(0, dp(44), 1f))
            addView(qrImportButton, LinearLayout.LayoutParams(0, dp(44), 1f).apply { leftMargin = dp(6) })
        }, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))
        qrExportButton = brandSmallButton(getString(R.string.apl_qr_export_show), ButtonTone.GHOST).apply {
            setOnClickListener { currentProfileId?.let(::confirmQrExport) }
        }
        qrCameraButton = brandSmallButton(getString(R.string.apl_qr_camera_scan), ButtonTone.GHOST).apply {
            setOnClickListener { requestQrCamera() }
        }
        panel.addView(qrCameraButton, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(44)))
        panel.addView(qrExportButton, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(44)))
        subscriptionButton = brandSmallButton(getString(R.string.apl_subscription_import), ButtonTone.GHOST).apply {
            setOnClickListener { showSavedSubscriptions() }
        }
        panel.addView(subscriptionButton, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(44)))
        return panel
    }

    private fun showProfileMenu() {
        if (profileChoices.isEmpty()) return

        val rows = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(6), dp(6), dp(6), dp(6))
            background = roundedSurface(GRAPHITE, SOFT_GRAY, 14f)
        }
        val scroll = ScrollView(this).apply {
            isFillViewport = true
            addView(rows)
        }
        val popupHeight = minOf(dp(390), dp(118) + profileChoices.size * dp(52))
        profilePopup?.dismiss()
        val popup = PopupWindow(
            scroll,
            profileSelectorShell.width,
            popupHeight,
            true,
        ).apply {
            isOutsideTouchable = true
            setBackgroundDrawable(ColorDrawable(Color.TRANSPARENT))
            elevation = dp(12).toFloat()
            inputMethodMode = PopupWindow.INPUT_METHOD_NOT_NEEDED
        }
        profilePopup = popup
        popup.setOnDismissListener {
            if (profilePopup === popup) profilePopup = null
        }

        val selectedKey = currentSelectionKey()
        val radioTint = ColorStateList(
            arrayOf(
                intArrayOf(android.R.attr.state_checked),
                intArrayOf(-android.R.attr.state_checked),
            ),
            intArrayOf(MINT, SOFT_GRAY),
        )

        val quickActions = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER
        }
        fun quickAction(label: String, onClick: () -> Unit): TextView =
            TextView(this).apply {
                text = label
                textSize = 12f
                setTextColor(MINT_LIGHT)
                setTypeface(typeface, Typeface.BOLD)
                gravity = Gravity.CENTER
                maxLines = 1
                ellipsize = TextUtils.TruncateAt.END
                setAutoSizeTextTypeUniformWithConfiguration(
                    11,
                    12,
                    1,
                    TypedValue.COMPLEX_UNIT_SP,
                )
                setPadding(dp(5), 0, dp(5), 0)
                background = roundedRipple(GRAPHITE, MINT_RIPPLE, 10f, MINT)
                isClickable = true
                isFocusable = true
                setOnClickListener {
                    popup.dismiss()
                    onClick()
                }
            }
        quickActions.addView(
            quickAction(getString(R.string.apl_websites_54646)) { showSiteExclusionsDialog() },
            LinearLayout.LayoutParams(0, dp(48), 0.8f),
        )
        quickActions.addView(
            quickAction(getString(R.string.apl_applications_39c4b)) { showAppExclusionsDialog() },
            LinearLayout.LayoutParams(0, dp(48), 1.4f).apply { leftMargin = dp(6) },
        )
        quickActions.addView(
            quickAction(getString(R.string.apl_log_97c45)) { showPoolEventsDialog() },
            LinearLayout.LayoutParams(0, dp(48), 0.8f).apply { leftMargin = dp(6) },
        )
        quickActions.visibility = View.GONE

        profileChoices.forEach { choice ->
            rows.addView(
                RadioButton(this).apply {
                    text = choice.menuLabel
                    textSize = 16f
                    setTextColor(WHITE)
                    gravity = Gravity.CENTER_VERTICAL
                    isChecked = choice.key == selectedKey
                    buttonTintList = radioTint
                    minHeight = 0
                    minWidth = 0
                    setPadding(dp(10), 0, dp(12), 0)
                    background = roundedRipple(GRAPHITE, MINT_RIPPLE, 10f)
                    setOnClickListener {
                        popup.dismiss()
                        when {
                            currentState == ProxyVpnService.STATE_CONNECTED ||
                                currentState == ProxyVpnService.STATE_CONNECTING -> {
                                if (choice.key != currentSelectionKey()) {
                                    requestLiveSwitch(choice)
                                }
                            }
                            currentState == ProxyVpnService.STATE_DISCONNECTING ||
                                switchInProgress -> Unit
                            else -> applySelection(choice)
                        }
                    }
                },
                LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    dp(52),
                ),
            )
        }

        rows.addView(View(this).apply {
            setBackgroundColor(Color.argb(70, 200, 210, 220))
        }, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(1)).apply {
            topMargin = dp(4)
            bottomMargin = dp(4)
        })

        val restoreToggle = CheckBox(this).apply {
            text = getString(R.string.apl_revert_to_priority_proxy_after_d9b06)
            textSize = 13.5f
            setTextColor(WHITE)
            buttonTintList = ColorStateList(
                arrayOf(
                    intArrayOf(android.R.attr.state_checked),
                    intArrayOf(-android.R.attr.state_checked),
                ),
                intArrayOf(MINT, SOFT_GRAY),
            )
            isChecked = store.getRestorePolicy() == PrimaryRestorePolicy.RETURN_TO_PRIMARY
            isEnabled = currentState in editableStates && !switchInProgress
            alpha = if (isEnabled) 1f else 0.55f
            setPadding(dp(8), 0, dp(8), 0)
            setOnCheckedChangeListener { _, checked ->
                runCatching {
                    store.setRestorePolicy(
                        if (checked) PrimaryRestorePolicy.RETURN_TO_PRIMARY
                        else PrimaryRestorePolicy.STAY_ON_CURRENT,
                    )
                }.onFailure { if(it is ManagedRecoveryRequiredException || it is ProfileAuthorityBusyException) { popup.dismiss();showManagedResult(storageError(it,R.string.managed_unavailable)) } }
            }
        }
        rows.addView(
            restoreToggle,
            LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(46)),
        )

        popup.showAsDropDown(profileSelectorShell, 0, dp(6))
    }

    private fun refreshProfileChoices(selectedKey: String?) {
        val profiles = runCatching { store.listProfiles() }.getOrElse {
            renderState(ProxyVpnService.STATE_ERROR, getString(R.string.apl_failed_to_read_saved_profiles_64a09))
            emptyList()
        }
        val primaryId = runCatching { store.getPrimaryProfileId() }.getOrNull()
        val now = System.currentTimeMillis()
        profileChoices = buildList {
            if (profiles.isNotEmpty()) {
                add(ProfileChoice(AUTO_KEY, ChoiceKind.AUTO, null, getString(R.string.apl_auto_8dca2), getString(R.string.apl_auto_8dca2)))
            }
            profiles.forEach { profile ->
                val health = runCatching { poolUiStore.getHealth(profile.id) }.getOrNull()
                val fresh = health?.takeIf { now - it.checkedAtMs <= HEALTH_STALE_AFTER_MS }
                val prefix = if (profile.id == primaryId) "★ " else ""
                val suffix = when (fresh?.status) {
                    ProxyHealthStatus.CHECKING -> getString(R.string.apl_checked_6a779)
                    ProxyHealthStatus.AVAILABLE -> fresh.latencyMs?.let { getString(R.string.apl_latency_milliseconds, it) } ?: getString(R.string.apl_available_c75e3)
                    ProxyHealthStatus.UNAVAILABLE -> getString(R.string.apl_unavailable_bee71)
                    else -> ""
                }
                add(
                    ProfileChoice(
                        key = profile.id,
                        kind = ChoiceKind.PROFILE,
                        profileId = profile.id,
                        label = profile.name,
                        menuLabel = "$prefix${profile.name}$suffix",
                    ),
                )
            }
        }

        val choice = profileChoices.firstOrNull { it.key == selectedKey }
            ?: profileChoices.firstOrNull()
        if (choice == null) {
            profileSelectionText.text = getString(R.string.apl_add_a_proxy_31af8)
            currentProfileId = null
        } else {
            profileSelectionText.text = choice.label
            currentProfileId = choice.profileId
        }
        if (::homeProfileText.isInitialized) {
            homeProfileText.text = getString(R.string.apl_profile_309fc) + (choice?.label ?: getString(R.string.apl_not_configured_6153e))
        }
        updateProfileControls()
    }

    private fun startProfileHealthScan() {
        if (healthScanInProgress) return
        if (currentState == ProxyVpnService.STATE_CONNECTED ||
            currentState == ProxyVpnService.STATE_CONNECTING ||
            currentState == ProxyVpnService.STATE_DISCONNECTING
        ) return

        val profiles = runCatching { store.listProfiles() }.getOrDefault(emptyList())
        if (profiles.isEmpty()) return
        healthScanInProgress = true
        Thread({
            try {
                val probe = ProxyProtocolProbe()
                profiles.forEach { profile ->
                    poolUiStore.setHealth(profile.id, ProxyHealthStatus.CHECKING, null)
                    mainHandler.post { refreshProfileChoices(currentSelectionKey()) }
                    val resolved = runCatching { store.loadProfile(profile.id) }.getOrNull()
                    val measured = resolved?.let {
                        runCatching { probe.resolveMeasured(it.profile, it.password) }.getOrNull()
                    }
                    if (measured == null) {
                        poolUiStore.setHealth(profile.id, ProxyHealthStatus.UNAVAILABLE, null)
                    } else {
                        poolUiStore.setHealth(profile.id, ProxyHealthStatus.AVAILABLE, measured.latencyMs)
                    }
                    mainHandler.post { refreshProfileChoices(currentSelectionKey()) }
                }
            } finally {
                healthScanInProgress = false
            }
        }, "APL-profile-health").start()
    }

    private fun showSiteExclusionsDialog() {
        val entries = runCatching { store.getSiteExclusions() }.getOrDefault(emptyList()).toMutableList()
        val input = EditText(this).apply {
            hint = "example.com"
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_URI
            // Domain/IP input remains LTR inside the Arabic RTL interface.
            textDirection = View.TEXT_DIRECTION_LTR
            layoutDirection = View.LAYOUT_DIRECTION_LTR
            setSingleLine(true)
            textSize = 15f
            setTextColor(NAVY)
            setHintTextColor(DISABLED_FG)
            setPadding(dp(13), dp(10), dp(13), dp(10))
            background = roundedSurface(WHITE, SOFT_GRAY, 11f)
        }
        val list = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }

        fun renderEntries() {
            list.removeAllViews()
            if (entries.isEmpty()) {
                list.addView(TextView(this).apply {
                    text = getString(R.string.apl_no_exclusions_added_ed689)
                    textSize = 13f
                    setTextColor(DISABLED_FG)
                    setPadding(dp(4), dp(8), dp(4), dp(4))
                })
                return
            }
            entries.forEach { host ->
                val row = LinearLayout(this).apply {
                    orientation = LinearLayout.HORIZONTAL
                    gravity = Gravity.CENTER_VERTICAL
                    setPadding(0, dp(3), 0, dp(3))
                }
                row.addView(TextView(this).apply {
                    text = host
                    textSize = 14f
                    setTextColor(NAVY)
                }, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
                row.addView(Button(this).apply {
                    text = getString(R.string.apl_delete_be99b)
                    isAllCaps = false
                    setOnClickListener {
                        entries.remove(host)
                        renderEntries()
                    }
                })
                list.addView(row)
            }
        }

        fun addEntry() {
            val raw = input.text.toString()
            if (raw.isBlank()) return
            val normalized = try {
                SiteExclusionPolicy.normalize(raw)
            } catch (e: IllegalArgumentException) {
                input.error = e.message ?: getString(R.string.apl_check_the_site_address_cfb0f)
                return
            }
            if (normalized == null) {
                input.error = getString(R.string.apl_enter_site_address_6948f)
                return
            }
            if (normalized !in entries) {
                entries.add(normalized)
                entries.sort()
            }
            input.setText("")
            input.error = null
            renderEntries()
        }

        val addButton = Button(this).apply {
            text = getString(R.string.apl_add_71038)
            isAllCaps = false
            setOnClickListener { addEntry() }
        }
        val inputRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            addView(input, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
            addView(addButton, LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                marginStart = dp(8)
            })
        }
        val content = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(4), dp(4), dp(4), 0)
            addView(TextView(this@MainActivity).apply {
                text = getString(R.string.site_exclusions_help)
                textSize = 13f
                setTextColor(GRAPHITE)
                setPadding(0, 0, 0, dp(10))
            })
            addView(inputRow)
            addView(list, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                topMargin = dp(8)
            })
        }
        renderEntries()

        val dialog = AlertDialog.Builder(this)
            .setTitle(getString(R.string.apl_exclusions_f4f81))
            .setView(content)
            .setNegativeButton(getString(R.string.apl_cancel_8fbe9), null)
            .setPositiveButton(getString(R.string.apl_save_b4d30), null)
            .create()
        dialog.setOnShowListener {
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                if (input.text.toString().isNotBlank()) addEntry()
                val normalized = try {
                    SiteExclusionPolicy.normalizeAll(entries)
                } catch (e: IllegalArgumentException) {
                    input.error = e.message ?: getString(R.string.apl_check_the_list_of_exceptions_7e571)
                    return@setOnClickListener
                }
                try {
                    store.setSiteExclusions(normalized)
                } catch (error: Exception) {
                    input.error = getString(storageError(error,R.string.apl_failed_to_save_exceptions_1877d))
                    return@setOnClickListener
                }
                dialog.dismiss()
                if (currentState == ProxyVpnService.STATE_CONNECTED ||
                    currentState == ProxyVpnService.STATE_CONNECTING
                ) {
                    selectedChoice()?.let { requestLiveSwitch(it, getString(R.string.apl_we_apply_exceptions_66519)) }
                } else {
                    val detail = if (normalized.isEmpty()) getString(R.string.apl_exceptions_cleared_7e206)
                    else getString(R.string.apl_exclusions_saved_count, normalized.size)
                    renderState(currentState, detail)
                }
            }
        }
        dialog.show()
    }

    private fun showAppExclusionsDialog() {
        val loadingContent = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(dp(24), dp(18), dp(24), dp(18))
            addView(
                ProgressBar(this@MainActivity).apply {
                    isIndeterminate = true
                    contentDescription = getString(R.string.apl_loading_a_list_of_applications_92b3a)
                },
                LinearLayout.LayoutParams(dp(32), dp(32)),
            )
            addView(
                TextView(this@MainActivity).apply {
                    text = getString(R.string.apl_loading_the_list_of_application_8f04d)
                    textSize = 15f
                    setTextColor(NAVY)
                    setPadding(dp(16), 0, 0, 0)
                },
                LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f),
            )
        }
        val loadingDialog = AlertDialog.Builder(this)
            .setTitle(getString(R.string.apl_app_exclusions_7910b))
            .setView(loadingContent)
            .setNegativeButton(getString(R.string.apl_cancel_8fbe9), null)
            .create()
        appExclusionLoadingDialog?.dismiss()
        appExclusionLoadingDialog = loadingDialog
        loadingDialog.setOnDismissListener {
            if (appExclusionLoadingDialog === loadingDialog) {
                appExclusionLoadingDialog = null
            }
        }
        loadingDialog.show()

        val selected = runCatching {
            store.getAppExclusions().toMutableSet()
        }.getOrDefault(mutableSetOf())

        Thread({
            val appsResult = runCatching {
                val launcherIntent = Intent(Intent.ACTION_MAIN)
                    .addCategory(Intent.CATEGORY_LAUNCHER)
                packageManager.queryIntentActivities(launcherIntent, 0)
                    .mapNotNull { info ->
                        val packageId = info.activityInfo?.packageName
                            ?: return@mapNotNull null
                        if (packageId == packageName) return@mapNotNull null
                        val label = info.loadLabel(packageManager)
                            ?.toString()
                            ?.trim()
                            .orEmpty()
                        InstalledApp(packageId, label.ifEmpty { packageId })
                    }
                    .distinctBy { it.packageId }
                    .sortedWith(
                        compareBy<InstalledApp> {
                            it.label.lowercase(Locale.getDefault())
                        }.thenBy { it.packageId },
                    )
            }

            mainHandler.post {
                if (isFinishing || isDestroyed || !loadingDialog.isShowing) {
                    return@post
                }
                loadingDialog.dismiss()

                val apps = appsResult.getOrElse {
                    showAppExclusionsLoadError()
                    return@post
                }
                if (apps.isEmpty()) {
                    showAppExclusionsLoadError()
                    return@post
                }
                showAppExclusionsPicker(apps, selected)
            }
        }, "apl-app-exclusions-loader").start()
    }

    private fun showAppExclusionsLoadError() {
        if (isFinishing || isDestroyed) return
        AlertDialog.Builder(this)
            .setTitle(getString(R.string.apl_app_exclusions_7910b))
            .setMessage(getString(R.string.apl_failed_to_get_list_of_installed_4db23))
            .setPositiveButton(getString(R.string.apl_close_a7a40), null)
            .show()
    }

    private fun showAppExclusionsPicker(
        apps: List<InstalledApp>,
        selected: MutableSet<String>,
    ) {
        val labels = apps.map { it.label }.toTypedArray()
        val checked = BooleanArray(apps.size) { apps[it].packageId in selected }
        val dialog = AlertDialog.Builder(this)
            .setTitle(getString(R.string.apl_app_exclusions_7910b))
            .setMultiChoiceItems(labels, checked) { _, index, enabled ->
                val packageId = apps[index].packageId
                if (enabled) selected.add(packageId) else selected.remove(packageId)
            }
            .setNegativeButton(getString(R.string.apl_cancel_8fbe9), null)
            .setPositiveButton(getString(R.string.apl_save_b4d30), null)
            .create()

        dialog.setOnShowListener {
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                try {
                    store.setAppExclusions(selected)
                } catch (error: Exception) {
                    renderState(
                        ProxyVpnService.STATE_ERROR,
                        getString(storageError(error,R.string.apl_failed_to_save_application_exce_43bab)),
                    )
                    return@setOnClickListener
                }
                dialog.dismiss()
                if (currentState == ProxyVpnService.STATE_CONNECTED ||
                    currentState == ProxyVpnService.STATE_CONNECTING
                ) {
                    selectedChoice()?.let {
                        requestLiveSwitch(it, getString(R.string.apl_applying_application_exceptions_fb591))
                    }
                } else {
                    val count = store.getAppExclusions().size
                    val detail = if (count == 0) {
                        getString(R.string.apl_application_exceptions_cleared_2d716)
                    } else {
                        getString(R.string.apl_apps_bypassing_count, count)
                    }
                    renderState(currentState, detail)
                }
            }
        }
        dialog.show()
    }

    private fun showPoolEventsDialog() {
        val events = runCatching { poolUiStore.listEvents(20) }.getOrDefault(emptyList())
        val formatter = SimpleDateFormat("dd.MM HH:mm:ss", Locale.getDefault())
        val message = if (events.isEmpty()) {
            getString(R.string.apl_the_magazine_is_still_empty_b5bab)
        } else {
            events.joinToString("\n") { event ->
                val time = formatter.format(Date(event.timestampMs))
                val name = event.profileName?.let { " · $it" }.orEmpty()
                "$time · ${poolEventLabel(event.type)}$name"
            }
        }
        AlertDialog.Builder(this)
            .setTitle(getString(R.string.apl_log_97c45))
            .setMessage(message)
            .setPositiveButton(getString(R.string.apl_close_a7a40), null)
            .show()
    }

    private fun poolEventLabel(type: String): String = when (type) {
        "proxy unavailable" -> getString(R.string.apl_proxy_unavailable_35b04)
        "switched" -> getString(R.string.apl_switched_4c72e)
        "restored" -> getString(R.string.apl_main_restored_290c9)
        "network changed" -> getString(R.string.apl_network_change_50fc1)
        else -> type
    }

    private fun applySelection(choice: ProfileChoice): Boolean {
        if(managedSubscriptions!=null) cancelSubscription()
        return try {
            when (choice.kind) {
                ChoiceKind.AUTO -> {
                    if (store.listProfiles().isEmpty()) {
                        renderState(ProxyVpnService.STATE_ERROR, getString(R.string.apl_add_at_least_one_proxy_first_a29bb))
                        return false
                    }
                    store.setAutoProfileSelection(true)
                    currentProfileId = null
                }
                ChoiceKind.PROFILE -> {
                    val id = choice.profileId ?: return false
                    store.setActiveProfile(id)
                    currentProfileId = id
                }
            }
            profileSelectionText.text = choice.label
            updateProfileControls()
            true
        } catch (error: Exception) {
            if(error is ProfileAuthorityBusyException) showManagedResult(R.string.managed_busy)
            else renderState(ProxyVpnService.STATE_ERROR, getString(storageError(error,R.string.apl_failed_to_select_proxy_c4629)))
            refreshProfileChoices(currentSelectionKey())
            false
        }
    }

    private fun requestLiveSwitch(
        choice: ProfileChoice,
        detail: String = getString(R.string.apl_switching_to_profile, choice.label),
    ) {
        pendingSwitchChoice = choice
        pendingSwitchDetail = detail
        switchInProgress = true
        profileSelectionText.text = choice.label
        renderState(ProxyVpnService.STATE_DISCONNECTING, detail)
        disconnectVpn(detail)
    }

    private fun handlePendingSwitchState(state: String, detail: String?) {
        if (!switchInProgress) return

        if (state == ProxyVpnService.STATE_DISCONNECTED) {
            val choice = pendingSwitchChoice ?: run {
                pendingSwitchDetail = null
                switchInProgress = false
                updateProfileControls()
                return
            }
            val reconnectDetail = pendingSwitchDetail ?: getString(R.string.apl_switching_to_profile, choice.label)
            mainHandler.postDelayed({
                if (!switchInProgress || pendingSwitchChoice?.key != choice.key) return@postDelayed
                if (applySelection(choice)) {
                    pendingSwitchChoice = null
                    pendingSwitchDetail = null
                    connectVpn(reconnectDetail)
                } else {
                    pendingSwitchChoice = null
                    pendingSwitchDetail = null
                    switchInProgress = false
                    updateProfileControls()
                }
            }, SWITCH_RECONNECT_DELAY_MS)
        } else if (state == ProxyVpnService.STATE_CONNECTED || state == ProxyVpnService.STATE_ERROR) {
            pendingSwitchChoice = null
            pendingSwitchDetail = null
            switchInProgress = false
            refreshProfileChoices(currentSelectionKey())
            renderState(state, detail)
        }
    }

    private fun currentSelectionKey(): String {
        return if (runCatching { store.isAutoProfileSelection() }.getOrDefault(false)) {
            AUTO_KEY
        } else {
            store.getActiveProfileId() ?: AUTO_KEY
        }
    }

    private fun selectedChoice(): ProfileChoice? =
        profileChoices.firstOrNull { it.key == currentSelectionKey() }

    private fun canBatchImport(): Boolean =
        !isFinishing && !isDestroyed && currentState == ProxyVpnService.STATE_DISCONNECTED &&
            !switchInProgress && !batchFileReadInProgress && !batchFilePending && !qrImagePending && subscriptionFetch == null &&
            !qrCameraPermissionPending && qrCameraPermissionOutcome == null && qrCameraDialog == null && poolUiStore.getTunnelState(ProxyVpnService.STATE_DISCONNECTED) == ProxyVpnService.STATE_DISCONNECTED

    private fun showBatchImport() {
        if (!canBatchImport()) return
        batchImportGeneration++
        val input = EditText(this).apply {
            hint = "host:port"
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_MULTI_LINE or InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS
            transformationMethod = android.text.method.PasswordTransformationMethod.getInstance()
            minLines = 3
            maxLines = 6
            isSaveEnabled = false
            if (Build.VERSION.SDK_INT >= 26) {
                importantForAutofill = View.IMPORTANT_FOR_AUTOFILL_NO
                imeOptions = imeOptions or android.view.inputmethod.EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING
            }
            filters = arrayOf(android.text.InputFilter.LengthFilter(ProxyBatchImport.MAX_BYTES + 1))
        }
        val dialog = AlertDialog.Builder(this)
            .setTitle(getString(R.string.apl_import_proxy_link))
            .setMessage("TXT · CSV · JSON · XML")
            .setView(input)
            .setNegativeButton(getString(R.string.apl_cancel_8fbe9), null)
            .setNeutralButton(R.string.apl_import_choose_file) { _, _ ->
                if (canBatchImport()) {
                    batchFilePending = true
                    try {
                        startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
                            addCategory(Intent.CATEGORY_OPENABLE)
                            type = "*/*"
                            putExtra(Intent.EXTRA_MIME_TYPES, arrayOf(
                                "text/plain", "text/csv", "text/tab-separated-values",
                                "application/csv", "application/json", "text/json", "application/xml", "text/xml",
                                "application/octet-stream"))
                            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                        }, BATCH_FILE_REQUEST)
                    } catch (_: Exception) {
                        batchFilePending = false
                        showImportFailure()
                    }
                }
            }
            .setPositiveButton(getString(R.string.apl_import_proxy_preview), null)
            .create()
        dialog.window?.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        dialog.setOnDismissListener { input.text.clear() }
        dialog.show()
        dialog.window?.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
            val items = ProxyStructuredImport.parseBatch(input.text.toString())
            if (items == null || !canBatchImport()) {
                input.error = getString(R.string.apl_import_proxy_invalid)
            } else {
                dialog.dismiss()
                showBatchPreview(items)
            }
        }
    }

    private fun trackSubscriptionDialog(dialog: AlertDialog) {
        subscriptionDialog = dialog
        dialog.setOnDismissListener {
            if (subscriptionDialog === dialog) subscriptionDialog = null
        }
        dialog.window?.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        dialog.show()
        dialog.window?.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
    }

    private fun showSavedSubscriptions() {
        if (!cameraUiResumed) return
        if(canRecoveryReview()) {
            val managed=managedSubscriptions
            if(managed!=null) { syncManagedSession();managed.recover() }
            else showManagedResult(R.string.managed_recovery_required)
            return
        }
        if (!canBatchImport()) return
        val sources = runCatching { subscriptionStore.list() }.getOrElse {
            showImportFailure()
            return
        }
        val labels = sources.mapIndexed { index, source -> "${index + 1}. ${source.host}" }.toTypedArray()
        val builder = AlertDialog.Builder(this)
            .setTitle(R.string.apl_saved_subscriptions)
            .setNegativeButton(R.string.apl_cancel_8fbe9, null)
            .setNeutralButton(R.string.apl_subscription_import) { _, _ -> showSubscriptionInput() }
            .setPositiveButton(R.string.apl_subscription_save_url) { _, _ -> showSubscriptionInput(true) }
        if (labels.isEmpty()) builder.setMessage(R.string.apl_subscription_empty)
        else builder.setItems(labels) { _, index -> showSavedSubscriptionActions(sources[index]) }
        trackSubscriptionDialog(builder.create())
    }

    private fun showSavedSubscriptionActions(source: SavedSubscription) {
        if (!cameraUiResumed || !canBatchImport()) return
        if(store.requiresManagedRecovery()) { showSavedSubscriptions();return }
        val managed=managedSubscriptions
        if(managed!=null) {
            syncManagedSession()
            val labels=intArrayOf(R.string.apl_subscription_download,R.string.managed_rollback_title,R.string.apl_subscription_remove,R.string.apl_delete_profile_b745f)
            trackSubscriptionDialog(AlertDialog.Builder(this).setTitle(source.host)
                .setItems(labels.map { getString(it) }.toTypedArray()) { _,index ->
                    if(!cameraUiResumed || !canBatchImport()) return@setItems
                    when(index) {
                        0 -> {
                            val request=managed.beginFetch(source)
                            val fetch=request?.let { runCatching { ProxySubscriptionFetch(it.url) }.getOrNull() }
                            if(fetch==null || request==null) { managed.invalidate();showImportFailure() }
                            else startSubscription(fetch,source,request)
                        }
                        1 -> managed.rollback(source)
                        2 -> managed.remove(source)
                        3 -> showManagedProfileDeletion(source,managed)
                    }
                }.setNegativeButton(R.string.apl_cancel_8fbe9,null).create())
            return
        }
        trackSubscriptionDialog(AlertDialog.Builder(this)
            .setTitle(source.host)
            .setMessage(R.string.apl_subscription_refresh_notice)
            .setNegativeButton(R.string.apl_cancel_8fbe9, null)
            .setNeutralButton(R.string.apl_subscription_remove) { _, _ ->
                confirmRemoveSubscription(source)
            }
            .setPositiveButton(R.string.apl_subscription_download) { _, _ ->
                if (!cameraUiResumed || !canBatchImport()) return@setPositiveButton
                val fetch = runCatching { ProxySubscriptionFetch(subscriptionStore.source(source)) }.getOrNull()
                if (fetch == null) showImportFailure() else startSubscription(fetch, source)
            }.create())
    }

    /** Selected/active/priority rows cannot be deleted implicitly. The store checks all protection again. */
    private fun showManagedProfileDeletion(source:SavedSubscription,managed:ManagedSubscriptionController) {
        if(!ManagedSubscriptionActivation.ENABLED || !cameraUiResumed || !canBatchImport()) return
        val choices=runCatching { store.listProfiles().filter { store.managedOwner(it.id)==source.id &&
            it.id!=currentProfileId && it.id!=store.getActiveProfileId() && it.id!=store.getPrimaryProfileId() } }.getOrElse {
            showManagedResult(R.string.managed_unavailable);return
        }
        if(choices.isEmpty()) { showManagedResult(R.string.managed_stale);return }
        val labels=choices.map { p ->
            val name=p.name.filter { !it.isISOControl() && Character.getType(it)!=Character.FORMAT.toInt() }.take(160)
            val host=p.host.filter { !it.isISOControl() && Character.getType(it)!=Character.FORMAT.toInt() }.take(253)
            "$name · ${p.type.name} · $host:${p.port}"
        }.toTypedArray()
        trackSubscriptionDialog(AlertDialog.Builder(this).setTitle(R.string.apl_delete_profile_b745f)
            .setItems(labels) { _,index ->
                if(!cameraUiResumed || !canBatchImport()) return@setItems
                val profile=choices[index]
                val current=runCatching { store.loadProfile(profile.id) }.getOrNull()
                if(current==null || current.profile!=profile || runCatching { store.managedOwner(profile.id) }.getOrNull()!=source.id) {
                    showManagedResult(R.string.managed_stale);return@setItems
                }
                syncManagedSession();managed.delete(current)
            }.setNegativeButton(R.string.managed_cancel,null).create())
    }

    private fun confirmRemoveSubscription(source: SavedSubscription) {
        if (!cameraUiResumed || !canBatchImport()) return
        trackSubscriptionDialog(AlertDialog.Builder(this)
            .setTitle(source.host)
            .setMessage(R.string.apl_subscription_remove_notice)
            .setNegativeButton(R.string.apl_cancel_8fbe9, null)
            .setPositiveButton(R.string.apl_subscription_remove) { _, _ ->
                if (!cameraUiResumed || !canBatchImport()) return@setPositiveButton
                if(!store.additiveSourceRemovalAllowed(source)) {
                    showManagedResult(if(store.requiresManagedRecovery()) R.string.managed_recovery_required else R.string.managed_unavailable)
                    return@setPositiveButton
                }
                if (runCatching { subscriptionStore.remove(source) }.getOrDefault(false)) showSavedSubscriptions()
                else showImportFailure()
            }.create())
    }

    private fun showSubscriptionInput(saveOnly: Boolean = false) {
        if (!cameraUiResumed || !canBatchImport()) return
        val input = EditText(this).apply {
            hint = "https://"
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD or InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS
            transformationMethod = android.text.method.PasswordTransformationMethod.getInstance()
            setSingleLine(true)
            isSaveEnabled = false
            importantForAutofill = View.IMPORTANT_FOR_AUTOFILL_NO
            imeOptions = imeOptions or android.view.inputmethod.EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING
            filters = arrayOf(android.text.InputFilter.LengthFilter(ProxySubscriptionImport.MAX_URL_BYTES + 1))
        }
        val dialog = AlertDialog.Builder(this)
            .setTitle(if (saveOnly) R.string.apl_subscription_save_url else R.string.apl_subscription_import)
            .setMessage(if (saveOnly) R.string.apl_subscription_save_notice else R.string.apl_subscription_notice)
            .setView(input)
            .setNegativeButton(R.string.apl_cancel_8fbe9, null)
            .setPositiveButton(if (saveOnly) R.string.apl_subscription_save_url else R.string.apl_subscription_download, null)
            .create()
        dialog.window?.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        subscriptionDialog = dialog
        dialog.setOnDismissListener {
            input.text.clear()
            if (subscriptionDialog === dialog) subscriptionDialog = null
        }
        dialog.show()
        dialog.window?.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
            if (!cameraUiResumed || !canBatchImport()) return@setOnClickListener
            val raw = input.text.toString()
            if (ProxySubscriptionImport.source(raw) == null) {
                input.error = getString(R.string.apl_import_proxy_invalid)
                return@setOnClickListener
            }
            if (saveOnly) {
                if (runCatching { subscriptionStore.add(raw) }.isFailure) {
                    input.error = getString(R.string.apl_failed_to_save_profile_securely_c836f)
                    return@setOnClickListener
                }
                dialog.dismiss()
                showSavedSubscriptions()
                return@setOnClickListener
            }
            val fetch = runCatching { ProxySubscriptionFetch(raw) }.getOrNull()
            if (fetch == null) { input.error = getString(R.string.apl_import_proxy_invalid); return@setOnClickListener }
            dialog.dismiss()
            startSubscription(fetch)
        }
    }

    private fun startSubscription(fetch: ProxySubscriptionFetch, source: SavedSubscription? = null,
                                  managedRequest: ManagedSubscriptionController.Request? = null) {
        if (!cameraUiResumed || !canBatchImport()) { fetch.cancel();managedSubscriptions?.invalidate();return }
        subscriptionFetch = fetch
        managedFetchRequest = managedRequest
        val progress = AlertDialog.Builder(this)
            .setMessage(R.string.apl_subscription_loading)
            .setNegativeButton(R.string.apl_cancel_8fbe9, null)
            .create()
        progress.window?.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        subscriptionProgress = progress
        progress.setOnDismissListener {
            if (subscriptionFetch === fetch) cancelSubscription()
        }
        progress.show()
        updateProfileControls()
        Thread {
            val items = fetch.load()
            mainHandler.post {
                if (subscriptionFetch !== fetch) return@post
                subscriptionFetch = null
                managedFetchRequest = null
                subscriptionProgress = null
                progress.dismiss()
                if (isFinishing || isDestroyed) return@post
                updateProfileControls()
                if (!cameraUiResumed || !canBatchImport()) return@post
                if (managedRequest != null) { managedSubscriptions?.receive(managedRequest,items);return@post }
                if (items == null) showImportFailure()
                else if (source == null) showBatchPreview(items)
                else if (runCatching { subscriptionStore.contains(source) }.getOrDefault(false)) showBatchPreview(items, source)
                else showImportFailure()
            }
        }.apply { isDaemon = true }.start()
    }

    private fun cancelSubscription() {
        managedSubscriptions?.invalidate()
        val active = subscriptionFetch
        subscriptionFetch = null
        managedFetchRequest = null
        active?.cancel()
        subscriptionDialog?.dismiss()
        subscriptionDialog = null
        subscriptionProgress?.dismiss()
        subscriptionProgress = null
        subscriptionReviewDialog?.dismiss()
        subscriptionReviewDialog = null
        if (!isFinishing && !isDestroyed && ::profileSelectorShell.isInitialized) updateProfileControls()
    }

    private fun showImportFailure() {
        if (!isFinishing && !isDestroyed) AlertDialog.Builder(this)
            .setMessage(getString(R.string.apl_import_proxy_invalid))
            .setPositiveButton(android.R.string.ok, null).show()
    }

    private fun showBatchPreview(items: List<ImportedProxy>, source: SavedSubscription? = null) {
        if (!canBatchImport()) return
        val baseline = runCatching { store.listProfiles() }.getOrElse { showImportFailure(); return }
        val review = if (source != null) SavedSubscriptionReview.prepare(source, items, baseline, android.os.SystemClock::elapsedRealtime) else null
        if (source != null && review == null) { showImportFailure(); return }
        val preview = review?.preview ?: runCatching { ProxyBatchImport.preview(items, baseline) }.getOrNull()
        if (preview == null) {
            showImportFailure()
            return
        }
        // No credentials or supplier-supplied labels are shown in this summary.
        val summary = getString(R.string.apl_profiles_30c61) + ": ${items.size}\n" +
            getString(R.string.apl_import_proxy_link) + ": ${preview.items.size}" +
            preview.items.joinToString(separator = "\n", prefix = "\n\n") { item ->
                val endpoint = if (':' in item.host) "[${item.host}]" else item.host
                "${item.type.name} · $endpoint:${item.port}"
            }
        val dialog = AlertDialog.Builder(this)
            .setTitle(getString(R.string.apl_import_proxy_preview))
            .setMessage(summary)
            .setNegativeButton(getString(R.string.apl_cancel_8fbe9), null)
            .setPositiveButton(getString(R.string.apl_save_b4d30), null)
            .create()
        dialog.window?.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        dialog.show()
        dialog.window?.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        if (review != null) {
            subscriptionReviewDialog = dialog
            dialog.setOnDismissListener {
                review.cancel()
                if (subscriptionReviewDialog === dialog) subscriptionReviewDialog = null
            }
        }
        val save = dialog.getButton(AlertDialog.BUTTON_POSITIVE)
        save.isEnabled = preview.items.isNotEmpty()
        save.setOnClickListener {
            if (!canBatchImport()) {
                dialog.dismiss()
                showImportFailure()
                return@setOnClickListener
            }
            try {
                val selection = currentSelectionKey()
                val approved = if (review == null) preview.items else {
                    val current = source?.takeIf { subscriptionStore.contains(it) }
                    review.confirm(current, store.listProfiles(), cameraUiResumed)
                        ?: error("Subscription review expired or changed")
                }
                val count = store.appendImportedProfiles(approved)
                refreshProfileChoices(selection)
                renderState(ProxyVpnService.STATE_DISCONNECTED, getString(R.string.apl_import_proxy_link) + ": $count")
                dialog.dismiss()
            } catch (error: Exception) {
                dialog.dismiss()
                refreshProfileChoices(currentSelectionKey())
                AlertDialog.Builder(this).setMessage(getString(storageError(error,R.string.apl_failed_to_save_profile_securely_c836f)))
                    .setPositiveButton(android.R.string.ok, null).show()
            }
        }
    }

    private fun importSelectedTextFile(uri: android.net.Uri) {
        if (!canBatchImport() || uri.scheme != "content") return
        val generation = ++batchImportGeneration
        batchFileReadInProgress = true
        updateProfileControls()
        Thread {
            val items = runCatching {
                contentResolver.openInputStream(uri)?.use(ProxyBatchImport::readText)?.let(ProxyStructuredImport::parseBatch)
            }.getOrNull()
            mainHandler.post {
                batchFileReadInProgress = false
                if (isFinishing || isDestroyed) return@post
                updateProfileControls()
                if (generation != batchImportGeneration || !canBatchImport()) return@post
                if (items == null) showImportFailure() else showBatchPreview(items)
            }
        }.apply { isDaemon = true }.start()
    }

    private fun chooseQrImage() {
        if (!canBatchImport()) return
        qrImagePending = true
        try {
            startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
                addCategory(Intent.CATEGORY_OPENABLE)
                type = "image/*"
                putExtra(Intent.EXTRA_MIME_TYPES, arrayOf("image/png", "image/jpeg", "image/webp"))
                addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            }, QR_IMAGE_REQUEST)
        } catch (_: Exception) {
            qrImagePending = false
            showImportFailure()
        }
    }

    private fun importSelectedQrImage(uri: android.net.Uri) {
        if (!canBatchImport() || uri.scheme != "content") return
        val generation = ++batchImportGeneration
        batchFileReadInProgress = true
        updateProfileControls()
        Thread {
            val items = runCatching {
                contentResolver.openInputStream(uri)?.use(ProxyQrImageReader::read)
            }.getOrNull()
            mainHandler.post {
                batchFileReadInProgress = false
                if (isFinishing || isDestroyed) return@post
                updateProfileControls()
                if (generation != batchImportGeneration || !canBatchImport()) return@post
                if (items == null) showImportFailure() else showBatchPreview(items)
            }
        }.apply { isDaemon = true }.start()
    }

    private fun requestQrCamera() {
        if (!cameraUiResumed || !canBatchImport()) return
        if (!packageManager.hasSystemFeature(PackageManager.FEATURE_CAMERA)) {
            showQrCameraError(R.string.apl_qr_camera_unavailable)
            return
        }
        if (checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) {
            openQrCamera()
        } else {
            qrCameraPermissionPending = true
            updateProfileControls()
            try {
                requestPermissions(arrayOf(Manifest.permission.CAMERA), QR_CAMERA_PERMISSION)
            } catch (_: Exception) {
                qrCameraPermissionPending = false
                updateProfileControls()
                showQrCameraError(R.string.apl_qr_camera_denied)
            }
        }
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode != QR_CAMERA_PERMISSION || !qrCameraPermissionPending) return
        qrCameraPermissionPending = false
        qrCameraPermissionOutcome = grantResults.singleOrNull() == PackageManager.PERMISSION_GRANTED &&
            checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED
        consumeCameraPermission()
    }

    private fun consumeCameraPermission() {
        if (!cameraUiResumed) return
        val granted = qrCameraPermissionOutcome ?: return
        qrCameraPermissionOutcome = null
        updateProfileControls()
        if (!canBatchImport()) return
        if (granted) openQrCamera() else showQrCameraError(R.string.apl_qr_camera_denied)
    }

    private fun openQrCamera() {
        if (!cameraUiResumed || !canBatchImport() ||
            checkSelfPermission(Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) return
        val scanner = ProxyQrCameraDialog(this,
            onClosed = { closed ->
                if (qrCameraDialog === closed) qrCameraDialog = null
                if (!isFinishing && !isDestroyed) updateProfileControls()
            },
            onResult = { items ->
                if (cameraUiResumed && canBatchImport()) showBatchPreview(items)
            },
            onFailure = { showQrCameraError(R.string.apl_qr_camera_unavailable) })
        qrCameraDialog = scanner
        updateProfileControls()
        scanner.show()
    }

    private fun showQrCameraError(message: Int) {
        if (!cameraUiResumed || isFinishing || isDestroyed) return
        AlertDialog.Builder(this).setMessage(message)
            .setPositiveButton(android.R.string.ok, null).show()
    }

    private fun canExportQr(profileId: String): Boolean =
        canBatchImport() && currentSelectionKey() == profileId && currentProfileId == profileId

    private fun confirmQrExport(profileId: String) {
        if (!canExportQr(profileId)) return
        val metadata = runCatching { store.listProfiles().firstOrNull { it.id == profileId } }.getOrNull()
        if (metadata == null || metadata.type == ProxyType.AUTO) {
            showQrExportFailure()
            return
        }
        qrExportDialog?.dismiss()
        val confirmation = AlertDialog.Builder(this)
            .setTitle(getString(R.string.apl_qr_export_confirm))
            .setMessage(getString(R.string.apl_qr_export_warning))
            .setNegativeButton(getString(R.string.apl_cancel_8fbe9), null)
            .setPositiveButton(getString(R.string.apl_qr_export_show)) { _, _ ->
                if (canExportQr(profileId)) displaySavedQr(profileId)
            }.create()
        confirmation.window?.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        qrExportDialog = confirmation
        confirmation.setOnDismissListener {
            if (qrExportDialog === confirmation) qrExportDialog = null
        }
        confirmation.show()
    }

    private fun showQrExportFailure() {
        if (isFinishing || isDestroyed) return
        AlertDialog.Builder(this).setMessage(getString(R.string.apl_qr_export_failed))
            .setPositiveButton(android.R.string.ok, null).show()
    }

    private fun displaySavedQr(profileId: String) {
        if (!canExportQr(profileId)) return
        val matrix = runCatching {
            val saved = store.loadProfile(profileId) ?: return@runCatching null
            ProxyQrExport.matrix(saved.profile, saved.password)
        }.getOrNull()
        if (matrix == null) {
            showQrExportFailure()
            return
        }
        val maxSide = minOf(1024, dp(300), resources.displayMetrics.widthPixels - dp(64),
            resources.displayMetrics.heightPixels - dp(180))
        val scale = maxSide / matrix.width
        if (scale < 2) {
            showQrExportFailure()
            return
        }
        val side = matrix.width * scale
        val pixels = IntArray(side * side) { i ->
            if (matrix.get((i % side) / scale, (i / side) / scale)) Color.BLACK else Color.WHITE
        }
        val bitmap = try {
            android.graphics.Bitmap.createBitmap(pixels, side, side, android.graphics.Bitmap.Config.ARGB_8888)
        } finally { pixels.fill(0) }
        val image = ImageView(this).apply {
            setImageBitmap(bitmap)
            scaleType = ImageView.ScaleType.CENTER
            contentDescription = getString(R.string.apl_qr_export_image)
            isSaveEnabled = false
        }
        val container = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setPadding(dp(16), dp(12), dp(16), dp(12))
            addView(image, LinearLayout.LayoutParams(side, side))
            addView(TextView(this@MainActivity).apply {
                text = getString(R.string.apl_qr_export_warning)
                textSize = 13f
                gravity = Gravity.CENTER
                setPadding(0, dp(10), 0, 0)
            })
        }
        val display = AlertDialog.Builder(this)
            .setTitle(getString(R.string.apl_qr_export_show))
            .setView(ScrollView(this).apply { addView(container) })
            .setNeutralButton(R.string.apl_qr_share_send, null)
            .setPositiveButton(android.R.string.ok, null)
            .create()
        display.window?.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        qrExportDialog = display
        display.setOnDismissListener {
            image.setImageDrawable(null)
            bitmap.recycle()
            if (qrExportDialog === display) qrExportDialog = null
        }
        display.show()
        display.getButton(AlertDialog.BUTTON_NEUTRAL).setOnClickListener {
            if (!cameraUiResumed || !canExportQr(profileId) || !display.isShowing || bitmap.isRecycled) return@setOnClickListener
            // Replace the QR dialog with a second disclosure confirmation. Do not keep
            // the rendered secret visible behind a separate, untracked dialog.
            display.dismiss()
            confirmQrShare(profileId)
        }
    }

    private fun confirmQrShare(profileId: String) {
        if (!cameraUiResumed || !canExportQr(profileId)) return
        val confirmation = AlertDialog.Builder(this)
            .setTitle(R.string.apl_qr_share_send)
            .setMessage(R.string.apl_qr_share_warning)
            .setNegativeButton(R.string.apl_cancel_8fbe9, null)
            .setPositiveButton(R.string.apl_qr_share_send) { _, _ ->
                if (cameraUiResumed && canExportQr(profileId)) shareSavedQr(profileId)
            }.create()
        confirmation.window?.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        qrExportDialog = confirmation
        confirmation.setOnDismissListener {
            if (qrExportDialog === confirmation) qrExportDialog = null
        }
        confirmation.show()
    }

    private fun shareSavedQr(profileId: String) {
        if (!cameraUiResumed || !canExportQr(profileId)) return
        var bitmap: android.graphics.Bitmap? = null
        try {
            val saved = store.loadProfile(profileId) ?: return showQrExportFailure()
            val matrix = ProxyQrExport.matrix(saved.profile, saved.password) ?: return showQrExportFailure()
            val scale = minOf(6, 1024 / matrix.width)
            if (scale < 2) return showQrExportFailure()
            val side = matrix.width * scale
            val pixels = IntArray(side * side) { i ->
                if (matrix.get((i % side) / scale, (i / side) / scale)) Color.BLACK else Color.WHITE
            }
            val rendered = try {
                android.graphics.Bitmap.createBitmap(pixels, side, side, android.graphics.Bitmap.Config.ARGB_8888)
            } finally { pixels.fill(0) }
            bitmap = rendered
            val chooser = ProxyQrShareProvider.prepare(this, rendered) ?: return showQrExportFailure()
            startActivity(chooser)
        } catch (_: Exception) {
            ProxyQrShareProvider.revokeCurrent(this)
            showQrExportFailure()
        } finally { bitmap?.recycle() }
    }

    private fun showProfileEditor(profileId: String?) {
        if (switchInProgress) return
        val creating = profileId == null
        val creatingWhileConnected = creating && currentState == ProxyVpnService.STATE_CONNECTED
        val editingWhileConnected = !creating && currentState == ProxyVpnService.STATE_CONNECTED
        if (creating) {
            if (currentState !in creatableStates) return
        } else if (currentState !in editableStates) {
            return
        }

        val existing = if (profileId == null) {
            null
        } else {
            runCatching { store.loadProfile(profileId) }.getOrNull()
        }

        val dialog = Dialog(this)
        val outer = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(18), dp(12), dp(18), dp(12))
            background = roundedSurface(WHITE, null, 22f)
        }

        val titleRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        titleRow.addView(TextView(this).apply {
            text = if (existing == null) getString(R.string.apl_new_proxy_29c0e) else getString(R.string.apl_edit_profile_4bc58)
            textSize = 20f
            setTextColor(NAVY)
            setTypeface(typeface, Typeface.BOLD)
            includeFontPadding = false
        }, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
        outer.addView(titleRow)

        val fields = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(0, dp(7), 0, 0)
        }

        val nameField = editorField(fields, getString(R.string.apl_name_0918b), getString(R.string.apl_for_example_basic_1589d))
        val hostField = editorField(fields, getString(R.string.apl_proxy_address_ef480), "proxy.example.com")
        hostField.textDirection = View.TEXT_DIRECTION_LTR
        hostField.layoutDirection = View.LAYOUT_DIRECTION_LTR
        val portField = editorField(
            fields,
            getString(R.string.apl_port_90947),
            "8000",
            InputType.TYPE_CLASS_NUMBER,
        )
        portField.textDirection = View.TEXT_DIRECTION_LTR
        portField.layoutDirection = View.LAYOUT_DIRECTION_LTR
        val usernameField = editorField(fields, getString(R.string.apl_username_5be12), getString(R.string.apl_optional_f6d95))
        val passwordField = editorField(
            fields,
            getString(R.string.apl_password_cb1a2),
            getString(R.string.apl_optional_f6d95),
            InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD,
        )

        fields.addView(editorLabel(getString(R.string.apl_protocol_b3680)))
        val typeSpinner = Spinner(this, Spinner.MODE_DROPDOWN).apply {
            adapter = ArrayAdapter(
                this@MainActivity,
                android.R.layout.simple_spinner_dropdown_item,
                listOf(
                    getString(R.string.apl_auto_protocol_56dd3),
                    "HTTP/HTTPS (CONNECT)",
                    "SOCKS5",
                    getString(R.string.apl_https_proxy_with_tls_93526),
                ),
            )
            setPadding(dp(12), 0, dp(10), 0)
            background = roundedSurface(WHITE, SOFT_GRAY, 12f)
        }
        fields.addView(
            typeSpinner,
            LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                dp(42),
            ).apply {
                topMargin = dp(3)
            },
        )

        if (creating) {
            titleRow.addView(brandSmallButton(getString(R.string.apl_import_proxy_link), ButtonTone.GHOST).apply {
                setOnClickListener {
                    val input = EditText(this@MainActivity).apply {
                        hint = "http://proxy.example.com:8080"
                        inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
                        isSaveEnabled = false
                        if (Build.VERSION.SDK_INT >= 26) {
                            importantForAutofill = View.IMPORTANT_FOR_AUTOFILL_NO
                        }
                        filters = arrayOf(android.text.InputFilter.LengthFilter(ProxyImport.MAX_INPUT + 1))
                    }
                    val preview = AlertDialog.Builder(this@MainActivity)
                        .setTitle(getString(R.string.apl_import_proxy_link))
                        .setView(input)
                        .setNegativeButton(getString(R.string.apl_cancel_8fbe9), null)
                        .setPositiveButton(getString(R.string.apl_import_proxy_preview), null)
                        .create()
                    preview.setOnDismissListener { input.text.clear() }
                    preview.show()
                    preview.window?.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
                    preview.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                        val item = ProxyImport.parse(input.text.toString())
                        if (item == null) {
                            input.error = getString(R.string.apl_import_proxy_invalid)
                            return@setOnClickListener
                        }
                        nameField.setText(item.name)
                        hostField.setText(item.host)
                        portField.setText(item.port.toString())
                        usernameField.setText(item.username)
                        passwordField.setText(item.password)
                        typeSpinner.setSelection(proxyTypes.indexOf(item.type))
                        preview.dismiss()
                    }
                }
            }, LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, dp(44)))
        }

        val primaryId = runCatching { store.getPrimaryProfileId() }.getOrNull()
        val primaryCheck = CheckBox(this).apply {
            text = getString(R.string.apl_priority_for_auto_mode_b65c0)
            textSize = 13.5f
            setTextColor(NAVY)
            buttonTintList = ColorStateList(
                arrayOf(
                    intArrayOf(android.R.attr.state_checked),
                    intArrayOf(-android.R.attr.state_checked),
                ),
                intArrayOf(MINT, SOFT_GRAY),
            )
            isChecked = existing?.profile?.id?.let { it == primaryId } ?: (primaryId == null)
            isEnabled = !creatingWhileConnected
            alpha = if (isEnabled) 1f else 0.55f
            setPadding(dp(3), 0, 0, 0)
        }
        fields.addView(
            primaryCheck,
            LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(38)),
        )

        existing?.let {
            nameField.setText(it.profile.name)
            hostField.setText(it.profile.host)
            portField.setText(String.format(Locale.ROOT, "%d", it.profile.port))
            usernameField.setText(it.profile.username.orEmpty())
            passwordField.setText(it.password.orEmpty())
            typeSpinner.setSelection(proxyTypes.indexOf(it.profile.type).coerceAtLeast(0))
        }

        outer.addView(
            fields,
            LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT,
            ),
        )

        val actions = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, dp(9), 0, 0)
        }

        if (existing != null) {
            actions.addView(
                brandSmallButton(getString(R.string.apl_delete_be99b), ButtonTone.DANGER).apply {
                    isEnabled = !editingWhileConnected
                    alpha = if (isEnabled) 1f else 0.5f
                    setOnClickListener {
                        AlertDialog.Builder(this@MainActivity)
                            .setTitle(getString(R.string.apl_delete_profile_b745f))
                            .setMessage(existing.profile.name)
                            .setNegativeButton(getString(R.string.apl_cancel_8fbe9), null)
                            .setPositiveButton(getString(R.string.apl_delete_be99b)) { _, _ ->
                                if(managedSubscriptions!=null && store.hasManagedOwner(existing.profile.id)) {
                                    if(!cameraUiResumed || !canBatchImport()) return@setPositiveButton
                                    syncManagedSession()
                                    if(managedSubscriptions?.delete(existing)==true) dialog.dismiss()
                                } else {
                                    deleteProfile(existing.profile.id)
                                    dialog.dismiss()
                                }
                            }
                            .show()
                    }
                },
                LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.WRAP_CONTENT,
                    dp(44),
                ),
            )
        }

        actions.addView(
            View(this),
            LinearLayout.LayoutParams(0, 1, 1f),
        )

        actions.addView(
            brandSmallButton(getString(R.string.apl_cancel_8fbe9), ButtonTone.GHOST).apply {
                setOnClickListener { dialog.dismiss() }
            },
            LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                dp(44),
            ),
        )
        actions.addView(
            brandSmallButton(getString(R.string.apl_save_b4d30), ButtonTone.MINT).apply {
                setOnClickListener {
                    val host = hostField.text.toString().trim()
                    val port = portField.text.toString().toIntOrNull()
                    if (host.isBlank()) {
                        hostField.error = getString(R.string.apl_enter_proxy_address_6ecda)
                        return@setOnClickListener
                    }
                    if (port == null || port !in 1..65535) {
                        portField.error = getString(R.string.apl_port_1_65535_ea034)
                        return@setOnClickListener
                    }

                    val username = usernameField.text.toString().trim().takeIf { it.isNotBlank() }
                    val password = if (username != null) {
                        passwordField.text.toString().toCharArray()
                    } else {
                        null
                    }
                    val type = proxyTypes.getOrElse(typeSpinner.selectedItemPosition) { ProxyType.AUTO }
                    val id = existing?.profile?.id ?: "profile-${UUID.randomUUID()}"
                    val name = nameField.text.toString().trim().ifBlank { "$host:$port" }

                    val profile = ProxyProfile(
                        id = id,
                        name = name,
                        host = host,
                        port = port,
                        type = type,
                        username = username,
                    )

                    if(managedSubscriptions!=null && existing!=null && store.hasManagedOwner(id)) {
                        try {
                            if(!cameraUiResumed || !canBatchImport() ||
                                primaryCheck.isChecked != (store.getPrimaryProfileId()==id)) {
                                hostField.error=getString(R.string.managed_stale)
                                return@setOnClickListener
                            }
                            syncManagedSession()
                            if(managedSubscriptions?.edit(existing,profile,password)==true) dialog.dismiss()
                        } finally { password?.fill('\u0000') }
                        return@setOnClickListener
                    }
                    try {
                        store.saveProfile(
                            profile,
                            password,
                            makeActive = !creatingWhileConnected,
                        )
                        if (!creatingWhileConnected) {
                            val currentPrimary = store.getPrimaryProfileId()
                            if (primaryCheck.isChecked || currentPrimary == null) {
                                store.setPrimaryProfileId(id)
                            } else if (currentPrimary == id) {
                                store.listProfiles()
                                    .firstOrNull { it.id != id }
                                    ?.let { store.setPrimaryProfileId(it.id) }
                            }
                        }
                    } catch (error: Exception) {
                        hostField.error = getString(storageError(error,R.string.apl_failed_to_save_profile_securely_c836f))
                        return@setOnClickListener
                    } finally {
                        password?.fill('\u0000')
                    }

                    if (creatingWhileConnected) {
                        refreshProfileChoices(currentSelectionKey())
                    } else {
                        currentProfileId = id
                        refreshProfileChoices(id)
                        if (editingWhileConnected) {
                            profileChoices.firstOrNull { it.key == id }?.let {
                                requestLiveSwitch(it, getString(R.string.apl_applying_profile_changes_79c0c))
                            }
                        } else {
                            renderState(ProxyVpnService.STATE_DISCONNECTED, getString(R.string.apl_profile_saved, name))
                        }
                    }
                    dialog.dismiss()
                }
            },
            LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                dp(44),
            ).apply {
                leftMargin = dp(7)
            },
        )

        outer.addView(actions)

        dialog.setContentView(outer)
        dialog.setCanceledOnTouchOutside(true)
        dialog.show()
        dialog.window?.apply {
            addFlags(WindowManager.LayoutParams.FLAG_SECURE)
            setBackgroundDrawable(ColorDrawable(Color.TRANSPARENT))
            addFlags(WindowManager.LayoutParams.FLAG_DIM_BEHIND)
            attributes = attributes.apply { dimAmount = 0.62f }
            setLayout(
                (resources.displayMetrics.widthPixels * 0.92f).toInt(),
                ViewGroup.LayoutParams.WRAP_CONTENT,
            )
        }
    }

    private fun editorField(
        parent: LinearLayout,
        label: String,
        hint: String,
        inputType: Int = InputType.TYPE_CLASS_TEXT,
    ): EditText {
        parent.addView(editorLabel(label))
        return EditText(this).also {
            it.hint = hint
            it.inputType = inputType
            it.textSize = 15f
            it.setTextColor(NAVY)
            it.setHintTextColor(DISABLED_FG)
            it.setPadding(dp(13), 0, dp(13), 0)
            it.background = roundedSurface(WHITE, SOFT_GRAY, 11f)
            parent.addView(
                it,
                LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    dp(42),
                ).apply {
                    topMargin = dp(3)
                    bottomMargin = dp(6)
                },
            )
        }
    }

    private fun editorLabel(text: String): TextView =
        TextView(this).apply {
            this.text = text
            textSize = 11.5f
            setTextColor(GRAPHITE)
            setTypeface(typeface, Typeface.BOLD)
            includeFontPadding = false
        }

    private fun deleteProfile(id: String) {
        try {
            store.deleteProfile(id)
            poolUiStore.removeHealth(id)
        } catch (error: Exception) {
            if(error is ProfileAuthorityBusyException) showManagedResult(R.string.managed_busy)
            else renderState(ProxyVpnService.STATE_ERROR, getString(storageError(error,R.string.apl_failed_to_delete_profile_838f1)))
            return
        }
        refreshProfileChoices(currentSelectionKey())
        renderState(ProxyVpnService.STATE_DISCONNECTED, getString(R.string.apl_profile_deleted_925ef))
    }

    private fun saveSelectionAndRequestVpnPermission() {
        val choice = selectedChoice()
        if (choice == null) {
            renderState(ProxyVpnService.STATE_DISCONNECTED, getString(R.string.apl_first_add_a_proxy_aefe9))
            showProfileEditor(null)
            return
        }
        if (!applySelection(choice)) return
        requestVpnPermissionOrConnect()
    }

    private fun requestVpnPermissionOrConnect() {
        val permissionIntent = VpnService.prepare(this)
        if (permissionIntent != null) {
            renderState(ProxyVpnService.STATE_DISCONNECTED, getString(R.string.apl_allow_the_creation_of_a_vpn_con_d0338))
            @Suppress("DEPRECATION")
            startActivityForResult(permissionIntent, VPN_REQUEST)
        } else {
            connectVpn()
        }
    }

    private fun reconcileTunnelAfterResume() {
        val persistedState = poolUiStore.getTunnelState(currentState)
        val persistedDetail = poolUiStore.getTunnelDetail()
        val resumeState = TunnelResumeStatePolicy.effectiveState(
            renderedState = currentState,
            persistedState = persistedState,
        )
        if (resumeState != currentState) {
            renderState(resumeState, persistedDetail)
        }

        val permissionGranted = if (TunnelResumePolicy.requiresVpnPermissionCheck(resumeState)) {
            runCatching { VpnService.prepare(this) == null }.getOrDefault(false)
        } else {
            false
        }

        when (TunnelResumePolicy.decide(resumeState, permissionGranted)) {
            TunnelResumeAction.NONE -> Unit
            TunnelResumeAction.RECONCILE_SERVICE -> {
                startVpnService(ProxyVpnService.ACTION_RECONCILE)
            }
            TunnelResumeAction.RESET_FOR_PERMISSION -> {
                val detail = getString(R.string.apl_android_reset_vpn_permission_cl_6add7)
                poolUiStore.setTunnelState(ProxyVpnService.STATE_DISCONNECTED, detail)
                renderState(ProxyVpnService.STATE_DISCONNECTED, detail)
            }
            TunnelResumeAction.RESET_STALE_DISCONNECT -> {
                val detail = getString(R.string.apl_vpn_is_disabled_you_can_connect_65e75)
                poolUiStore.setTunnelState(ProxyVpnService.STATE_DISCONNECTED, detail)
                renderState(ProxyVpnService.STATE_DISCONNECTED, detail)
            }
        }
    }

    private fun connectVpn(detail: String = getString(R.string.apl_checking_the_proxy_fc59b)) {
        poolUiStore.setTunnelState(ProxyVpnService.STATE_CONNECTING, detail)
        renderState(ProxyVpnService.STATE_CONNECTING, detail)
        startVpnService(ProxyVpnService.ACTION_CONNECT)
    }

    private fun startVpnService(action: String) {
        val intent = Intent(this, ProxyVpnService::class.java).setAction(action)
        startForegroundService(intent)
    }

    private fun disconnectVpn(detail: String = getString(R.string.apl_disconnecting_6a55f)) {
        poolUiStore.setTunnelState(ProxyVpnService.STATE_DISCONNECTING, detail)
        renderState(ProxyVpnService.STATE_DISCONNECTING, detail)
        startService(Intent(this, ProxyVpnService::class.java).setAction(ProxyVpnService.ACTION_DISCONNECT))
    }

    @Deprecated("Legacy result API keeps the zero-dependency dogfood client small")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == QR_IMAGE_REQUEST) {
            val expected = qrImagePending
            qrImagePending = false
            if (expected && resultCode == RESULT_OK) data?.data?.let(::importSelectedQrImage)
            updateProfileControls()
            return
        }
        if (requestCode == BATCH_FILE_REQUEST) {
            val expected = batchFilePending
            batchFilePending = false
            if (expected && resultCode == RESULT_OK) data?.data?.let(::importSelectedTextFile)
            updateProfileControls()
            return
        }
        if (requestCode != VPN_REQUEST) return
        if (resultCode == RESULT_OK) {
            connectVpn()
        } else {
            renderState(ProxyVpnService.STATE_DISCONNECTED, getString(R.string.apl_vpn_permission_not_granted_c24a8))
        }
    }

    private fun currentVersionName(): String = runCatching {
        if (Build.VERSION.SDK_INT >= 33) {
            packageManager
                .getPackageInfo(packageName, PackageManager.PackageInfoFlags.of(0))
                .versionName
                .orEmpty()
        } else {
            @Suppress("DEPRECATION")
            packageManager.getPackageInfo(packageName, 0).versionName.orEmpty()
        }
    }.getOrDefault("—").ifBlank { "—" }

    private fun renderState(state: String, detail: String?) {
        currentState = state
        if (state != ProxyVpnService.STATE_DISCONNECTED) qrExportDialog?.dismiss()
        if (state != ProxyVpnService.STATE_DISCONNECTED) {
            cancelSubscription()
            qrCameraPermissionPending = false
            qrCameraPermissionOutcome = null
            qrCameraDialog?.close()
        }
        val displayDetail = compactConnectionDetail(state, detail)

        connectionDetail.text = displayDetail
        if (::activityStateText.isInitialized) {
            activityStateText.text = displayDetail
            activityStateText.setTextColor(
                if (state == ProxyVpnService.STATE_CONNECTED) MINT_LIGHT else SOFT_GRAY,
            )
        }
        connectionDetail.setTextColor(
            when (state) {
                ProxyVpnService.STATE_CONNECTED -> MINT_LIGHT
                ProxyVpnService.STATE_ERROR -> ERROR_LIGHT
                else -> SOFT_GRAY
            },
        )

        connectButton.text = when {
            switchInProgress -> getString(R.string.apl_switching_b0760)
            state == ProxyVpnService.STATE_CONNECTED -> getString(R.string.apl_disconnect_bb5bd)
            state == ProxyVpnService.STATE_CONNECTING -> getString(R.string.apl_connecting_e2449)
            state == ProxyVpnService.STATE_DISCONNECTING -> getString(R.string.apl_disconnecting_6a55f)
            else -> getString(R.string.apl_connect_36b4c)
        }

        connectButton.contentDescription = connectButton.text
        connectButton.isEnabled =
            state != ProxyVpnService.STATE_DISCONNECTING && !switchInProgress

        val connected = state == ProxyVpnService.STATE_CONNECTED
        val connecting = state == ProxyVpnService.STATE_CONNECTING
        when {
            !connectButton.isEnabled -> {
                connectButton.setTextColor(SOFT_GRAY)
                connectButton.background = powerRipple(GRAPHITE, SOFT_GRAY, MINT_RIPPLE)
                connectButton.elevation = dp(4).toFloat()
            }
            connected -> {
                connectButton.setTextColor(MINT)
                connectButton.background = powerRipple(GRAPHITE, MINT, MINT_RIPPLE)
                connectButton.elevation = dp(10).toFloat()
            }
            connecting -> {
                connectButton.setTextColor(MINT_LIGHT)
                connectButton.background = powerRipple(GRAPHITE, MINT_LIGHT, MINT_RIPPLE)
                connectButton.elevation = dp(8).toFloat()
            }
            else -> {
                connectButton.setTextColor(WHITE)
                connectButton.background = powerRipple(GRAPHITE, SOFT_GRAY, MINT_RIPPLE)
                connectButton.elevation = dp(8).toFloat()
            }
        }

        updateProfileControls()
    }

    private fun compactConnectionDetail(state: String, detail: String?): String {
        if (switchInProgress) return getString(R.string.apl_changing_the_active_proxy_f5b3e)

        if (state == ProxyVpnService.STATE_ERROR) {
            return getString(R.string.apl_error_detail, detail ?: getString(R.string.apl_cannot_connect))
        }

        if (state == ProxyVpnService.STATE_CONNECTED && detail != null) {
            val parts = simplifyConnectionDetail(detail).split(" · ")
            val useful = if (parts.firstOrNull()?.startsWith("Подключено") == true) {
                parts.drop(1)
            } else {
                parts
            }
            return useful.take(2).joinToString(" · ").ifBlank { getString(R.string.apl_connection_active_6cfc7) }
        }

        if (state == ProxyVpnService.STATE_CONNECTING && !detail.isNullOrBlank()) {
            return simplifyConnectionDetail(detail)
                .removePrefix("Проверяем прокси…")
                .removePrefix(getString(R.string.apl_checking_the_proxy_fc59b))
                .trim()
                .ifBlank { getString(R.string.apl_checking_the_selected_proxy_8dcaa) }
        }

        if (state == ProxyVpnService.STATE_DISCONNECTING) {
            return getString(R.string.apl_ending_the_connection_170ca)
        }

        val choice = profileChoices.firstOrNull { it.key == currentSelectionKey() }
        return choice?.label ?: getString(R.string.apl_select_a_proxy_f0954)
    }

    private fun simplifyConnectionDetail(detail: String): String =
        detail
            .replace("HTTP/HTTPS (CONNECT)", "HTTP/HTTPS")
            .replace(". Создаём VPN…", "")
            .replace(". Создаём VPN...", "")
            .replace(" · Создаём VPN…", "")
            .replace(" · Создаём VPN...", "")
            .trim()

    private fun updateProfileControls() {
        syncManagedSession()
        val editable = currentState in editableStates && !switchInProgress
        val creatable = currentState in creatableStates && !switchInProgress
        val namedSelected = currentSelectionKey() != AUTO_KEY && currentProfileId != null

        profileSelectorShell.isEnabled =
            currentState != ProxyVpnService.STATE_DISCONNECTING && !switchInProgress
        profileSelectorShell.alpha = if (profileSelectorShell.isEnabled) 1f else 0.58f

        if (::batchImportButton.isInitialized) {
            batchImportButton.isEnabled = canBatchImport()
            batchImportButton.alpha = if (batchImportButton.isEnabled) 1f else 0.5f
        }
        if (::subscriptionButton.isInitialized) {
            subscriptionButton.isEnabled = canBatchImport() || canRecoveryReview()
            subscriptionButton.alpha = if (subscriptionButton.isEnabled) 1f else 0.5f
        }
        if (::qrImportButton.isInitialized) {
            qrImportButton.isEnabled = canBatchImport()
            qrImportButton.alpha = if (qrImportButton.isEnabled) 1f else 0.5f
        }
        if (::qrCameraButton.isInitialized) {
            qrCameraButton.isEnabled = canBatchImport()
            qrCameraButton.alpha = if (qrCameraButton.isEnabled) 1f else 0.5f
        }
        if (::qrExportButton.isInitialized) {
            val enabled = currentProfileId?.let(::canExportQr) == true
            qrExportButton.isEnabled = enabled
            qrExportButton.alpha = if (enabled) 1f else 0.5f
        }
        newProfileButton.isEnabled = creatable
        newProfileButton.alpha = if (creatable) 1f else 0.5f

        editProfileButton.visibility = if (namedSelected) View.VISIBLE else View.GONE
        editProfileButton.isEnabled = editable && namedSelected
        editProfileButton.alpha = if (editProfileButton.isEnabled) 1f else 0.5f
    }

    private fun profilePanelAction(
        text: String,
        tone: ButtonTone,
        metrics: ProfileActionMetrics,
    ): TextView =
        TextView(this).apply {
            this.text = text
            gravity = Gravity.CENTER
            maxLines = 1
            ellipsize = TextUtils.TruncateAt.END
            includeFontPadding = false
            setTypeface(typeface, Typeface.BOLD)
            setAutoSizeTextTypeUniformWithConfiguration(
                metrics.minTextSp,
                metrics.maxTextSp,
                1,
                TypedValue.COMPLEX_UNIT_SP,
            )
            setPadding(
                dp(metrics.horizontalTextPaddingDp),
                0,
                dp(metrics.horizontalTextPaddingDp),
                0,
            )
            minHeight = dp(48)
            minWidth = 0
            isClickable = true
            isFocusable = true
            contentDescription = text.replace("＋", "").trim()
            when (tone) {
                ButtonTone.MINT -> {
                    setTextColor(NAVY)
                    background = roundedRipple(
                        MINT,
                        MINT_LIGHT,
                        metrics.cornerRadiusDp,
                    )
                }
                ButtonTone.GHOST -> {
                    setTextColor(WHITE)
                    background = roundedRipple(
                        GRAPHITE,
                        MINT_RIPPLE,
                        metrics.cornerRadiusDp,
                        SOFT_GRAY,
                    )
                }
                ButtonTone.DANGER -> error("Unsupported profile action tone")
            }
        }

    private fun brandSmallButton(text: String, tone: ButtonTone): Button =
        Button(this).apply {
            this.text = text
            isAllCaps = false
            textSize = 14f
            setTypeface(typeface, Typeface.BOLD)
            minHeight = 0
            minWidth = 0
            setPadding(dp(12), 0, dp(12), 0)
            when (tone) {
                ButtonTone.MINT -> {
                    setTextColor(NAVY)
                    background = roundedRipple(MINT, MINT_LIGHT, 12f)
                }
                ButtonTone.GHOST -> {
                    setTextColor(WHITE)
                    background = roundedRipple(GRAPHITE, MINT_RIPPLE, 12f, SOFT_GRAY)
                }
                ButtonTone.DANGER -> {
                    setTextColor(ERROR_FG)
                    background = roundedRipple(WHITE, ERROR_SOFT, 12f, ERROR_SOFT)
                }
            }
        }

    private fun roundedSurface(
        fill: Int,
        stroke: Int?,
        radiusDp: Float,
    ): GradientDrawable =
        GradientDrawable().apply {
            shape = GradientDrawable.RECTANGLE
            setColor(fill)
            cornerRadius = dp(radiusDp).toFloat()
            if (stroke != null) setStroke(dp(1), stroke)
        }

    private fun roundedRipple(
        fill: Int,
        ripple: Int,
        radiusDp: Float,
        stroke: Int? = null,
    ): RippleDrawable =
        RippleDrawable(
            ColorStateList.valueOf(ripple),
            roundedSurface(fill, stroke, radiusDp),
            null,
        )

    private fun powerRipple(fill: Int, stroke: Int, ripple: Int): RippleDrawable {
        val content = GradientDrawable().apply {
            shape = GradientDrawable.OVAL
            setColor(fill)
            setStroke(dp(3), stroke)
        }
        return RippleDrawable(ColorStateList.valueOf(ripple), content, null)
    }

    private fun powerDiameterDp(): Int {
        val heightDp = resources.displayMetrics.heightPixels / resources.displayMetrics.density
        return when {
            heightDp < 650f -> 150
            heightDp < 740f -> 164
            else -> 176
        }
    }

    private fun dp(value: Int): Int =
        (value * resources.displayMetrics.density).toInt()

    private fun dp(value: Float): Int =
        (value * resources.displayMetrics.density).toInt()

    private data class InstalledApp(
        val packageId: String,
        val label: String,
    )

    private data class ProfileChoice(
        val key: String,
        val kind: ChoiceKind,
        val profileId: String?,
        val label: String,
        val menuLabel: String,
    )

    private enum class ChoiceKind {
        AUTO,
        PROFILE,
    }

    private enum class Destination {
        HOME,
        PROFILES,
        ACTIVITY,
        SETTINGS,
    }

    private enum class ButtonTone {
        MINT,
        GHOST,
        DANGER,
    }

    companion object {
        private const val VPN_REQUEST = 1001
        private const val AUTO_KEY = "__auto_profile_selection__"
        private const val SWITCH_RECONNECT_DELAY_MS = 700L
        private const val HEALTH_STALE_AFTER_MS = 5 * 60 * 1000L

        private val NAVY = Color.parseColor("#001432")
        private val MINT = Color.parseColor("#00C8A0")
        private val MINT_LIGHT = Color.parseColor("#78FAE6")
        private val SOFT_GRAY = Color.parseColor("#C8D2DC")
        private val GRAPHITE = Color.parseColor("#283246")
        private val WHITE = Color.parseColor("#FFFFFF")
        private val DISABLED_FG = Color.parseColor("#96AAA6")
        private val ERROR_SOFT = Color.parseColor("#FDEAEA")
        private val ERROR_FG = Color.parseColor("#8A1C1C")
        private val ERROR_LIGHT = Color.parseColor("#FFB4B4")
        private val MINT_RIPPLE = Color.argb(72, 0, 200, 160)

        private val editableStates = setOf(
            ProxyVpnService.STATE_DISCONNECTED,
            ProxyVpnService.STATE_CONNECTED,
            ProxyVpnService.STATE_ERROR,
        )
        private const val BATCH_FILE_REQUEST = 7203
        private const val QR_IMAGE_REQUEST = 7204
        private const val QR_CAMERA_PERMISSION = 7205
        private val creatableStates = editableStates + ProxyVpnService.STATE_CONNECTED
    }
}
