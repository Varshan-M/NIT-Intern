import 'dart:async';
import 'dart:convert';
import 'dart:io' show Platform, SocketException;
import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  runApp(const ArusuvaiApp());
}

class FirebaseConfig {
  static const String apiKey = 'AIzaSyAZxbW1yVEfWR3Dm0NIFiws33WTLZk3J4E';
  static const String projectId = 'manufacturing-order-audit';
}

class ArusuvaiApp extends StatelessWidget {
  const ArusuvaiApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Arusuvai',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorSchemeSeed: const Color(0xFFD97706),
        useMaterial3: true,
      ),
      home: const AuthScreen(),
    );
  }
}

class ApiHttpException implements Exception {
  final int statusCode;
  final String message;
  ApiHttpException(this.statusCode, this.message);
  @override
  String toString() => message;
}

class ApiClient {
  static String defaultBaseUrl() {
    const defined = String.fromEnvironment('API_URL', defaultValue: '');
    if (defined.isNotEmpty) return defined;
    if (kIsWeb) return 'http://localhost:8000';
    try {
      if (Platform.isAndroid) return 'http://10.38.68.222:8000';
    } catch (_) {}
    return 'http://localhost:8000';
  }

  static Future<String> resolveWorkingBaseUrl() async {
    const defined = String.fromEnvironment('API_URL', defaultValue: '');
    if (defined.isNotEmpty) return defined;
    final candidates = kIsWeb
        ? ['http://localhost:8000']
        : ['http://localhost:8000', 'http://10.38.68.222:8000', 'http://10.0.2.2:8000'];

    for (final url in candidates) {
      try {
        final res = await http.get(Uri.parse('$url/health')).timeout(const Duration(seconds: 2));
        if (res.statusCode == 200) return url;
      } catch (_) {}
    }
    return defaultBaseUrl();
  }

  String baseUrl;
  final String userId;
  final String? idToken;

  ApiClient({required this.baseUrl, required this.userId, this.idToken});

  Map<String, String> get _headers {
    final h = <String, String>{
      'Content-Type': 'application/json',
      'X-Mock-User-Id': userId,
      'X-Mock-Role': 'salesman',
    };
    if (idToken != null && idToken!.isNotEmpty) {
      h['Authorization'] = 'Bearer $idToken';
    }
    return h;
  }

  Future<List<dynamic>> getList(String path) async {
    final res = await http
        .get(Uri.parse('$baseUrl$path'), headers: _headers)
        .timeout(const Duration(seconds: 12));
    if (res.statusCode >= 400) {
      throw Exception('HTTP ${res.statusCode}: ${res.body}');
    }
    return jsonDecode(res.body) as List<dynamic>;
  }

  Future<Map<String, dynamic>> getMap(String path) async {
    final res = await http
        .get(Uri.parse('$baseUrl$path'), headers: _headers)
        .timeout(const Duration(seconds: 12));
    if (res.statusCode >= 400) {
      throw Exception('HTTP ${res.statusCode}: ${res.body}');
    }
    return jsonDecode(res.body) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> post(String path, Map<String, dynamic> body) async {
    final res = await http
        .post(Uri.parse('$baseUrl$path'), headers: _headers, body: jsonEncode(body))
        .timeout(const Duration(seconds: 12));
    if (res.statusCode >= 400) {
      String detail = 'HTTP ${res.statusCode}';
      try {
        final err = jsonDecode(res.body);
        detail = err['detail']?.toString() ?? detail;
      } catch (_) {}
      throw ApiHttpException(res.statusCode, detail);
    }
    return jsonDecode(res.body) as Map<String, dynamic>;
  }
}

class FirebaseAuthService {
  static Future<Map<String, dynamic>> signIn(String email, String password) async {
    const url =
        'https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=${FirebaseConfig.apiKey}';
    final res = await http.post(
      Uri.parse(url),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'email': email.trim(), 'password': password, 'returnSecureToken': true}),
    );
    final data = jsonDecode(res.body) as Map<String, dynamic>;
    if (res.statusCode >= 400) {
      final msg = data['error']?['message'] ?? 'Sign in failed';
      throw Exception(msg);
    }
    return data;
  }

  static Future<Map<String, dynamic>> signUp(String email, String password, String name) async {
    const url =
        'https://identitytoolkit.googleapis.com/v1/accounts:signUp?key=${FirebaseConfig.apiKey}';
    final res = await http.post(
      Uri.parse(url),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'email': email.trim(),
        'password': password,
        'displayName': name.trim(),
        'returnSecureToken': true,
      }),
    );
    final data = jsonDecode(res.body) as Map<String, dynamic>;
    if (res.statusCode >= 400) {
      final msg = data['error']?['message'] ?? 'Sign up failed';
      throw Exception(msg);
    }
    return data;
  }
}

class AuthScreen extends StatefulWidget {
  const AuthScreen({super.key});

  @override
  State<AuthScreen> createState() => _AuthScreenState();
}

class _AuthScreenState extends State<AuthScreen> {
  bool _isSignUp = false;
  bool _loading = false;
  String? _error;

  final _emailCtrl = TextEditingController();
  final _passCtrl = TextEditingController();
  final _nameCtrl = TextEditingController();
  final _phoneCtrl = TextEditingController();
  final _gstinCtrl = TextEditingController();
  final _addressCtrl = TextEditingController();

  String _accountType = 'customer';
  String _customerType = 'retailer';
  String _state = 'Tamil Nadu';

  Future<void> _submit() async {
    final messenger = ScaffoldMessenger.of(context);
    setState(() {
      _loading = true;
      _error = null;
    });

    try {
      final baseUrl = await ApiClient.resolveWorkingBaseUrl();
      if (_isSignUp) {
        if (_nameCtrl.text.trim().isEmpty || _phoneCtrl.text.trim().isEmpty) {
          throw Exception('Please enter your full name and phone number.');
        }
        final fb = await FirebaseAuthService.signUp(
          _emailCtrl.text,
          _passCtrl.text,
          _nameCtrl.text,
        );
        final uid = fb['localId'] as String;
        final token = fb['idToken'] as String;
        final displayName = _nameCtrl.text.trim();
        final api = ApiClient(baseUrl: baseUrl, userId: uid, idToken: token);
        bool syncedToMaster = false;
        try {
          await api.post('/auth/register-profile', {
            'name': displayName,
            'phone': _phoneCtrl.text.trim(),
            'accountType': _accountType,
            'customerType': _customerType,
            'state': _state,
            'stateCode': _state == 'Karnataka' ? '29' : '33',
            'gstin': _gstinCtrl.text.trim(),
            'address': _addressCtrl.text.trim(),
          });
          syncedToMaster = true;
        } catch (syncErr) {
          if (mounted) {
            messenger.showSnackBar(
              SnackBar(content: Text('Account created, but backend sync failed: $syncErr')),
            );
          }
        }
        if (!mounted) return;
        if (syncedToMaster) {
          messenger.showSnackBar(SnackBar(content: Text('Welcome to Arusuvai, $displayName!')));
        }
        Navigator.pushReplacement(
          context,
          MaterialPageRoute(
            builder: (_) => HomeShell(
              baseUrl: baseUrl,
              userId: uid,
              displayName: displayName,
              accountType: _accountType,
              idToken: token,
            ),
          ),
        );
      } else {
        final fb = await FirebaseAuthService.signIn(_emailCtrl.text, _passCtrl.text);
        final uid = fb['localId'] as String;
        final token = fb['idToken'] as String;
        final rawName = fb['displayName'] as String?;
        final emailPrefix = (_emailCtrl.text.trim().split('@').first);
        final displayName = (rawName != null && rawName.trim().isNotEmpty) ? rawName.trim() : emailPrefix;
        if (!mounted) return;
        Navigator.pushReplacement(
          context,
          MaterialPageRoute(
            builder: (_) => HomeShell(
              baseUrl: baseUrl,
              userId: uid,
              displayName: displayName,
              accountType: 'salesman',
              idToken: token,
            ),
          ),
        );
      }
    } catch (e) {
      setState(() => _error = e.toString().replaceFirst('Exception: ', ''));
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 420),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Center(
                    child: ClipRRect(
                      borderRadius: BorderRadius.circular(18),
                      child: Image.asset('assets/arusuvai-logo.png', width: 78, height: 78, fit: BoxFit.cover),
                    ),
                  ),
                  const SizedBox(height: 12),
                  const Text(
                    'Arusuvai',
                    textAlign: TextAlign.center,
                    style: TextStyle(fontSize: 26, fontWeight: FontWeight.bold),
                  ),
                  const Text(
                    'Customer & Field Order Portal',
                    textAlign: TextAlign.center,
                    style: TextStyle(color: Colors.grey),
                  ),
                  const SizedBox(height: 20),
                  SegmentedButton<bool>(
                    segments: const [
                      ButtonSegment(value: false, label: Text('Sign In')),
                      ButtonSegment(value: true, label: Text('Sign Up')),
                    ],
                    selected: {_isSignUp},
                    onSelectionChanged: (s) => setState(() {
                      _isSignUp = s.first;
                      _error = null;
                    }),
                  ),
                  const SizedBox(height: 16),
                  if (_error != null)
                    Container(
                      padding: const EdgeInsets.all(12),
                      margin: const EdgeInsets.only(bottom: 12),
                      decoration: BoxDecoration(
                        color: Colors.red.shade50,
                        borderRadius: BorderRadius.circular(8),
                        border: Border.all(color: Colors.red.shade200),
                      ),
                      child: Text(_error!, style: TextStyle(color: Colors.red.shade800, fontSize: 13)),
                    ),
                  if (_isSignUp) ...[
                    TextField(
                      controller: _nameCtrl,
                      decoration: const InputDecoration(labelText: 'Full Name / Store Name *', border: OutlineInputBorder()),
                    ),
                    const SizedBox(height: 12),
                    TextField(
                      controller: _phoneCtrl,
                      keyboardType: TextInputType.phone,
                      decoration: const InputDecoration(labelText: 'Phone Number *', border: OutlineInputBorder()),
                    ),
                    const SizedBox(height: 12),
                    DropdownButtonFormField<String>(
                      initialValue: _accountType,
                      decoration: const InputDecoration(labelText: 'Account Type', border: OutlineInputBorder()),
                      items: const [
                        DropdownMenuItem(value: 'customer', child: Text('Customer (Retailer / Distributor)')),
                        DropdownMenuItem(value: 'salesman', child: Text('Field Salesman')),
                      ],
                      onChanged: (v) => setState(() => _accountType = v!),
                    ),
                    if (_accountType == 'customer') ...[
                      const SizedBox(height: 12),
                      Row(
                        children: [
                          Expanded(
                            child: DropdownButtonFormField<String>(
                              initialValue: _customerType,
                              decoration: const InputDecoration(labelText: 'Type', border: OutlineInputBorder()),
                              items: const [
                                DropdownMenuItem(value: 'retailer', child: Text('Retailer')),
                                DropdownMenuItem(value: 'distributor', child: Text('Distributor')),
                              ],
                              onChanged: (v) => setState(() => _customerType = v!),
                            ),
                          ),
                          const SizedBox(width: 10),
                          Expanded(
                            child: DropdownButtonFormField<String>(
                              initialValue: _state,
                              decoration: const InputDecoration(labelText: 'State', border: OutlineInputBorder()),
                              items: const [
                                DropdownMenuItem(value: 'Tamil Nadu', child: Text('Tamil Nadu')),
                                DropdownMenuItem(value: 'Karnataka', child: Text('Karnataka')),
                                DropdownMenuItem(value: 'Kerala', child: Text('Kerala')),
                              ],
                              onChanged: (v) => setState(() => _state = v!),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 12),
                      TextField(
                        controller: _gstinCtrl,
                        decoration: const InputDecoration(labelText: 'GSTIN (Optional)', border: OutlineInputBorder()),
                      ),
                      const SizedBox(height: 12),
                      TextField(
                        controller: _addressCtrl,
                        decoration: const InputDecoration(labelText: 'Delivery Address', border: OutlineInputBorder()),
                      ),
                    ],
                    const SizedBox(height: 12),
                  ],
                  TextField(
                    controller: _emailCtrl,
                    keyboardType: TextInputType.emailAddress,
                    decoration: const InputDecoration(labelText: 'Email Address *', border: OutlineInputBorder()),
                  ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: _passCtrl,
                    obscureText: true,
                    decoration: const InputDecoration(labelText: 'Password (min 6 chars) *', border: OutlineInputBorder()),
                  ),
                  const SizedBox(height: 18),
                  FilledButton.icon(
                    onPressed: _loading ? null : _submit,
                    icon: Icon(_isSignUp ? Icons.person_add : Icons.login),
                    label: Text(_loading ? 'Please wait...' : (_isSignUp ? 'Create Account' : 'Sign In')),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class HomeShell extends StatefulWidget {
  final String baseUrl;
  final String userId;
  final String displayName;
  final String accountType;
  final String? idToken;

  const HomeShell({
    super.key,
    required this.baseUrl,
    required this.userId,
    required this.displayName,
    this.accountType = 'salesman',
    this.idToken,
  });

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int _tab = 0;
  late final ApiClient _api;
  late String _accountType;
  late String _displayName;
  List<dynamic> _customers = [];
  List<dynamic> _products = [];
  List<dynamic> _orders = [];
  Map<String, double> _stockByProduct = {};
  List<Map<String, dynamic>> _offlineQueue = [];
  bool _loading = false;
  bool _syncing = false;
  String? _loadError;

  @override
  void initState() {
    super.initState();
    _accountType = widget.accountType;
    _displayName = widget.displayName;
    _api = ApiClient(baseUrl: widget.baseUrl, userId: widget.userId, idToken: widget.idToken);
    _loadData();
  }

  Future<void> _loadData() async {
    setState(() {
      _loading = true;
      _loadError = null;
    });
    final prefs = await SharedPreferences.getInstance();
    final rawQueue = prefs.getString('offline_orders_${widget.userId}');
    if (rawQueue != null) {
      _offlineQueue = List<Map<String, dynamic>>.from(jsonDecode(rawQueue));
    }
    final cachedCustomers = prefs.getString('cached_customers');
    final cachedProducts = prefs.getString('cached_products');
    if (cachedCustomers != null && _customers.isEmpty) {
      _customers = jsonDecode(cachedCustomers) as List<dynamic>;
    }
    if (cachedProducts != null && _products.isEmpty) {
      _products = jsonDecode(cachedProducts) as List<dynamic>;
    }

    try {
      _api.baseUrl = await ApiClient.resolveWorkingBaseUrl();
      final meFuture = _api.getMap('/auth/me').catchError((_) => <String, dynamic>{});
      final stockFuture = _api.getList('/inventory/balances?itemType=finished').catchError((_) => <dynamic>[]);
      final results = await Future.wait([
        _api.getList('/masters/customers'),
        _api.getList('/masters/products'),
        _api.getList('/sales/orders'),
        meFuture,
        stockFuture,
      ]);
      final custList = results[0] as List<dynamic>;
      final prodList = results[1] as List<dynamic>;
      final ordList = results[2] as List<dynamic>;
      final me = results[3] as Map<String, dynamic>;
      final stockList = results[4] as List<dynamic>;
      final stockMap = <String, double>{};
      for (final s in stockList) {
        final item = s as Map<String, dynamic>;
        final id = item['itemId']?.toString();
        if (id != null) {
          stockMap[id] = (item['quantity'] as num?)?.toDouble() ?? 0.0;
        }
      }
      await prefs.setString('cached_customers', jsonEncode(custList));
      await prefs.setString('cached_products', jsonEncode(prodList));
      if (mounted) {
        setState(() {
          _customers = custList;
          _products = prodList;
          _orders = ordList;
          _stockByProduct = stockMap;
          if (me['accountType'] is String && (me['accountType'] as String).isNotEmpty) {
            _accountType = me['accountType'] as String;
          }
          if (me['name'] is String && (me['name'] as String).isNotEmpty) {
            _displayName = me['name'] as String;
          }
        });
      }
    } catch (_) {
      if (mounted) {
        setState(() {
          _loadError = 'Cannot reach backend (${_api.baseUrl}). Start uvicorn with --host 0.0.0.0 --port 8000.';
        });
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _syncOfflineOrders() async {
    if (_syncing || _offlineQueue.isEmpty) return;
    _syncing = true;
    final messenger = ScaffoldMessenger.of(context);
    _api.baseUrl = await ApiClient.resolveWorkingBaseUrl();
    final prefs = await SharedPreferences.getInstance();
    final snapshot = List<Map<String, dynamic>>.from(_offlineQueue);
    final remaining = <Map<String, dynamic>>[];
    int synced = 0;
    String? lastErr;
    for (final draft in snapshot) {
      try {
        await _api.post('/sales/orders', draft);
        synced++;
      } on ApiHttpException catch (e) {
        lastErr = e.message;
        // Discard stale drafts referencing deleted products/customers (404/400)
        if (e.statusCode != 404 && e.statusCode != 400) {
          remaining.add(draft);
        }
      } catch (e) {
        lastErr = e.toString();
        remaining.add(draft);
      }
    }
    _offlineQueue = remaining;
    await prefs.setString('offline_orders_${widget.userId}', jsonEncode(_offlineQueue));
    _syncing = false;
    if (mounted) {
      setState(() {});
      final msg = synced > 0
          ? 'Synced $synced order(s). Remaining: ${remaining.length}'
          : 'Sync failed: ${lastErr ?? "Check connection"}';
      messenger.showSnackBar(SnackBar(content: Text(msg)));
      if (synced > 0) _loadData();
    }
  }

  Future<void> _clearOfflineQueue() async {
    final prefs = await SharedPreferences.getInstance();
    _offlineQueue = [];
    await prefs.remove('offline_orders_${widget.userId}');
    if (mounted) {
      setState(() {});
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Cleared pending offline drafts.')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final isCustomer = _accountType == 'customer';
    final pages = [
      _NewOrderTab(
        api: _api,
        userId: widget.userId,
        displayName: _displayName,
        isCustomer: isCustomer,
        isLoading: _loading,
        customers: _customers,
        products: _products,
        stockByProduct: _stockByProduct,
        loadError: _loadError,
        onRetry: _loadData,
        onSubmitted: _loadData,
        onQueuedOffline: (draft) async {
          final prefs = await SharedPreferences.getInstance();
          _offlineQueue.add(draft);
          await prefs.setString('offline_orders_${widget.userId}', jsonEncode(_offlineQueue));
          setState(() {});
        },
      ),
      _OrdersHistoryTab(
        orders: _orders,
        offlineQueue: _offlineQueue,
        onSync: _syncOfflineOrders,
        onClearQueue: _clearOfflineQueue,
      ),
      if (!isCustomer) _CustomersTab(customers: _customers),
    ];

    final safeTab = _tab >= pages.length ? 0 : _tab;

    return Scaffold(
      appBar: AppBar(
        title: Text('Arusuvai • $_displayName', style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
        actions: [
          if (_offlineQueue.isNotEmpty)
            TextButton.icon(
              onPressed: _syncOfflineOrders,
              icon: const Icon(Icons.cloud_upload, size: 18),
              label: Text('Sync (${_offlineQueue.length})'),
            ),
          IconButton(onPressed: _loadData, icon: const Icon(Icons.refresh)),
          IconButton(
            onPressed: () {
              Navigator.pushReplacement(context, MaterialPageRoute(builder: (_) => const AuthScreen()));
            },
            icon: const Icon(Icons.logout),
          ),
        ],
      ),
      body: Column(
        children: [
          if (_loading) const LinearProgressIndicator(minHeight: 2),
          Expanded(child: pages[safeTab]),
        ],
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: safeTab,
        onDestinationSelected: (i) => setState(() => _tab = i),
        destinations: [
          NavigationDestination(
            icon: const Icon(Icons.add_shopping_cart),
            label: isCustomer ? 'Place Order' : 'New Order',
          ),
          const NavigationDestination(icon: Icon(Icons.receipt_long), label: 'My Orders'),
          if (!isCustomer) const NavigationDestination(icon: Icon(Icons.people), label: 'Customers'),
        ],
      ),
    );
  }
}

class _NewOrderTab extends StatefulWidget {
  final ApiClient api;
  final String userId;
  final String displayName;
  final bool isCustomer;
  final bool isLoading;
  final List<dynamic> customers;
  final List<dynamic> products;
  final Map<String, double> stockByProduct;
  final String? loadError;
  final VoidCallback onRetry;
  final VoidCallback onSubmitted;
  final Future<void> Function(Map<String, dynamic>) onQueuedOffline;

  const _NewOrderTab({
    required this.api,
    required this.userId,
    required this.displayName,
    required this.isCustomer,
    required this.isLoading,
    required this.customers,
    required this.products,
    required this.stockByProduct,
    required this.loadError,
    required this.onRetry,
    required this.onSubmitted,
    required this.onQueuedOffline,
  });

  @override
  State<_NewOrderTab> createState() => _NewOrderTabState();
}

class _NewOrderTabState extends State<_NewOrderTab> {
  String? _customerId;
  String? _productId;
  final _qtyController = TextEditingController();
  bool _submitting = false;

  void _pickCustomer(BuildContext context, String? currentId) {
    String query = '';
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (ctx) {
        return StatefulBuilder(
          builder: (ctx, setSheetState) {
            final filtered = widget.customers.where((raw) {
              final c = raw as Map<String, dynamic>;
              final text = '${c['name'] ?? ''} ${c['state'] ?? ''} ${c['customerType'] ?? ''}'.toLowerCase();
              return text.contains(query.toLowerCase());
            }).toList();

            return Padding(
              padding: EdgeInsets.only(
                bottom: MediaQuery.of(ctx).viewInsets.bottom,
                left: 16,
                right: 16,
              ),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  TextField(
                    decoration: const InputDecoration(
                      prefixIcon: Icon(Icons.search),
                      hintText: 'Search registered customer...',
                      border: OutlineInputBorder(),
                      isDense: true,
                    ),
                    onChanged: (v) => setSheetState(() => query = v),
                  ),
                  const SizedBox(height: 8),
                  ConstrainedBox(
                    constraints: const BoxConstraints(maxHeight: 320),
                    child: filtered.isEmpty
                        ? const Padding(
                            padding: EdgeInsets.all(20),
                            child: Text('No matching customer found. Tap "Other" below to add one.'),
                          )
                        : ListView.builder(
                            shrinkWrap: true,
                            itemCount: filtered.length,
                            itemBuilder: (_, i) {
                              final c = filtered[i] as Map<String, dynamic>;
                              final id = c['id']?.toString() ?? '';
                              final name = c['name']?.toString() ?? 'Customer';
                              final state = c['state']?.toString() ?? '';
                              final selected = id == currentId;
                              return ListTile(
                                leading: Icon(
                                  selected ? Icons.check_circle : Icons.storefront,
                                  color: selected ? Colors.amber.shade800 : null,
                                ),
                                title: Text(name, style: const TextStyle(fontWeight: FontWeight.w600)),
                                subtitle: Text(state),
                                onTap: () {
                                  setState(() => _customerId = id);
                                  Navigator.pop(ctx);
                                },
                              );
                            },
                          ),
                  ),
                  const Divider(),
                  ListTile(
                    leading: const Icon(Icons.person_add_alt_1, color: Color(0xFFD97706)),
                    title: const Text('Other (Add New Customer)', style: TextStyle(fontWeight: FontWeight.w600)),
                    onTap: () {
                      Navigator.pop(ctx);
                      _showNewCustomerDialog(context);
                    },
                  ),
                  const SizedBox(height: 8),
                ],
              ),
            );
          },
        );
      },
    );
  }

  void _showNewCustomerDialog(BuildContext context) {
    final nameCtrl = TextEditingController();
    final phoneCtrl = TextEditingController();
    String custType = 'retailer';
    String state = 'Tamil Nadu';
    bool saving = false;

    showDialog(
      context: context,
      builder: (dCtx) {
        return StatefulBuilder(
          builder: (dCtx, setDialogState) {
            return AlertDialog(
              title: const Text('Add New Customer'),
              content: SingleChildScrollView(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    TextField(
                      controller: nameCtrl,
                      decoration: const InputDecoration(labelText: 'Customer / Store Name *', border: OutlineInputBorder()),
                    ),
                    const SizedBox(height: 10),
                    TextField(
                      controller: phoneCtrl,
                      keyboardType: TextInputType.phone,
                      decoration: const InputDecoration(labelText: 'Phone Number', border: OutlineInputBorder()),
                    ),
                    const SizedBox(height: 10),
                    DropdownButtonFormField<String>(
                      initialValue: custType,
                      decoration: const InputDecoration(labelText: 'Type', border: OutlineInputBorder()),
                      items: const [
                        DropdownMenuItem(value: 'retailer', child: Text('Retailer')),
                        DropdownMenuItem(value: 'distributor', child: Text('Distributor')),
                      ],
                      onChanged: (v) => setDialogState(() => custType = v!),
                    ),
                    const SizedBox(height: 10),
                    DropdownButtonFormField<String>(
                      initialValue: state,
                      decoration: const InputDecoration(labelText: 'State', border: OutlineInputBorder()),
                      items: const [
                        DropdownMenuItem(value: 'Tamil Nadu', child: Text('Tamil Nadu')),
                        DropdownMenuItem(value: 'Karnataka', child: Text('Karnataka')),
                        DropdownMenuItem(value: 'Kerala', child: Text('Kerala')),
                      ],
                      onChanged: (v) => setDialogState(() => state = v!),
                    ),
                  ],
                ),
              ),
              actions: [
                TextButton(onPressed: () => Navigator.pop(dCtx), child: const Text('Cancel')),
                FilledButton(
                  onPressed: saving
                      ? null
                      : () async {
                          if (nameCtrl.text.trim().isEmpty) return;
                          final messenger = ScaffoldMessenger.of(context);
                          setDialogState(() => saving = true);
                          try {
                            final created = await widget.api.post('/masters/customers', {
                              'name': nameCtrl.text.trim(),
                              'phone': phoneCtrl.text.trim(),
                              'customerType': custType,
                              'state': state,
                              'stateCode': state == 'Karnataka' ? '29' : '33',
                            });
                            if (!dCtx.mounted) return;
                            Navigator.pop(dCtx);
                            setState(() => _customerId = created['id']?.toString());
                            widget.onSubmitted();
                            messenger.showSnackBar(SnackBar(content: Text('Added ${created['name']}')));
                          } catch (e) {
                            setDialogState(() => saving = false);
                            messenger.showSnackBar(SnackBar(content: Text('Failed: $e')));
                          }
                        },
                  child: Text(saving ? 'Saving...' : 'Save & Select'),
                ),
              ],
            );
          },
        );
      },
    );
  }

  void _pickProduct(BuildContext context, String? currentId) {
    showModalBottomSheet(
      context: context,
      showDragHandle: true,
      builder: (ctx) {
        if (widget.products.isEmpty) {
          return const Padding(
            padding: EdgeInsets.all(24),
            child: Text(
              'No products found in backend. Add products on the Web Dashboard (/masters) and tap Refresh.',
              textAlign: TextAlign.center,
            ),
          );
        }
        return ListView.builder(
          shrinkWrap: true,
          itemCount: widget.products.length,
          itemBuilder: (_, i) {
            final p = widget.products[i] as Map<String, dynamic>;
            final id = p['id']?.toString() ?? '';
            final name = p['name']?.toString() ?? 'Product';
            final price = p['sellingPriceRupees']?.toString() ?? '0';
            final avail = (widget.stockByProduct[id] ?? 0).toInt();
            final selected = id == currentId;
            return ListTile(
              leading: Icon(selected ? Icons.check_circle : Icons.inventory_2, color: selected ? Colors.amber.shade800 : null),
              title: Text(name, style: const TextStyle(fontWeight: FontWeight.w600)),
              subtitle: Text('₹$price / packet • Available: $avail pkts'),
              onTap: () {
                setState(() => _productId = id);
                Navigator.pop(ctx);
              },
            );
          },
        );
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    final validCustomerIds = widget.customers.map((c) => c['id']?.toString() ?? '').toSet();
    final validProductIds = widget.products.map((p) => p['id']?.toString() ?? '').toSet();
    // Do NOT auto-select on login — stay empty until the user selects!
    final selectedCustId = widget.isCustomer
        ? (validCustomerIds.contains(widget.userId)
            ? widget.userId
            : (widget.customers.isNotEmpty ? widget.customers.first['id']?.toString() : widget.userId))
        : (validCustomerIds.contains(_customerId) ? _customerId : null);
    final selectedProdId = validProductIds.contains(_productId) ? _productId : null;

    final selectedCustObj = selectedCustId == null
        ? null
        : widget.customers.cast<Map<String, dynamic>>().where((c) => c['id']?.toString() == selectedCustId).firstOrNull;
    final selectedProdObj = selectedProdId == null
        ? null
        : widget.products.cast<Map<String, dynamic>>().where((p) => p['id']?.toString() == selectedProdId).firstOrNull;

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        if (widget.loadError != null)
          Card(
            color: Colors.red.shade50,
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(widget.loadError!, style: TextStyle(color: Colors.red.shade900, fontSize: 12)),
                  const SizedBox(height: 8),
                  OutlinedButton.icon(
                    onPressed: widget.onRetry,
                    icon: const Icon(Icons.refresh, size: 16),
                    label: const Text('Retry Connection'),
                  ),
                ],
              ),
            ),
          ),
        if (!widget.isLoading && (widget.customers.isEmpty || widget.products.isEmpty))
          Card(
            color: Colors.amber.shade50,
            child: const Padding(
              padding: EdgeInsets.all(12),
              child: Text(
                'Catalog is syncing. Tap the Refresh icon (↻) at the top right to load items.',
                style: TextStyle(fontSize: 13),
              ),
            ),
          ),
        const SizedBox(height: 8),
        if (widget.isCustomer)
          Card(
            color: Colors.amber.shade50,
            child: ListTile(
              leading: const Icon(Icons.storefront),
              title: Text('Ordering as ${widget.displayName}', style: const TextStyle(fontWeight: FontWeight.w600)),
              subtitle: Text(selectedCustObj?['state']?.toString() ?? 'Registered Customer'),
            ),
          )
        else
          InkWell(
            onTap: () => _pickCustomer(context, selectedCustId),
            child: InputDecorator(
              decoration: InputDecoration(
                labelText: 'Customer (${widget.customers.length} available)',
                border: const OutlineInputBorder(),
                suffixIcon: const Icon(Icons.arrow_drop_down),
              ),
              child: Text(
                selectedCustObj != null
                    ? '${selectedCustObj['name']} (${selectedCustObj['state'] ?? ''})'
                    : 'Tap to select customer',
                style: TextStyle(
                  color: selectedCustObj != null ? Colors.black87 : Colors.grey.shade600,
                ),
              ),
            ),
          ),
        const SizedBox(height: 16),
        InkWell(
          onTap: () => _pickProduct(context, selectedProdId),
          child: InputDecorator(
            decoration: InputDecoration(
              labelText: 'Product (${widget.products.length} available)',
              border: const OutlineInputBorder(),
              suffixIcon: const Icon(Icons.arrow_drop_down),
            ),
            child: Text(
              selectedProdObj != null
                  ? '${selectedProdObj['name']} (₹${selectedProdObj['sellingPriceRupees']} • Avail: ${(widget.stockByProduct[selectedProdId] ?? 0).toInt()} pkts)'
                  : 'Tap to select product',
              style: TextStyle(
                color: selectedProdObj != null ? Colors.black87 : Colors.grey.shade600,
              ),
            ),
          ),
        ),
        const SizedBox(height: 16),
        TextField(
          controller: _qtyController,
          keyboardType: TextInputType.number,
          decoration: const InputDecoration(
            labelText: 'Quantity (Packets)',
            hintText: 'Enter number of packets',
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 24),
        FilledButton.icon(
          onPressed: _submitting || selectedCustId == null || selectedProdId == null
              ? null
              : () async {
                  final qty = int.tryParse(_qtyController.text.trim()) ?? 0;
                  final messenger = ScaffoldMessenger.of(context);
                  if (qty <= 0) {
                    messenger.showSnackBar(const SnackBar(content: Text('Please enter a valid quantity > 0')));
                    return;
                  }
                  setState(() => _submitting = true);
                  final payload = {
                    'customerId': selectedCustId,
                    'items': [
                      {'productId': selectedProdId, 'quantity': qty}
                    ],
                    'clientOfflineId': '${widget.userId}-${DateTime.now().millisecondsSinceEpoch}',
                  };
                  try {
                    widget.api.baseUrl = await ApiClient.resolveWorkingBaseUrl();
                    final order = await widget.api.post('/sales/orders', payload);
                    _qtyController.clear();
                    messenger.showSnackBar(
                      SnackBar(content: Text('Submitted ${order['orderNumber']}')),
                    );
                    widget.onSubmitted();
                  } on ApiHttpException catch (e) {
                    messenger.showSnackBar(
                      SnackBar(content: Text('Order rejected: ${e.message}')),
                    );
                  } on TimeoutException catch (_) {
                    await widget.onQueuedOffline(payload);
                    messenger.showSnackBar(
                      const SnackBar(content: Text('Network timeout — saved to Offline Queue')),
                    );
                  } on SocketException catch (_) {
                    await widget.onQueuedOffline(payload);
                    messenger.showSnackBar(
                      const SnackBar(content: Text('Network unavailable — saved to Offline Queue')),
                    );
                  } catch (e) {
                    await widget.onQueuedOffline(payload);
                    messenger.showSnackBar(
                      SnackBar(content: Text('Saved offline (${e.toString()})')),
                    );
                  } finally {
                    if (mounted) setState(() => _submitting = false);
                  }
                },
          icon: const Icon(Icons.send),
          label: Text(_submitting ? 'Submitting...' : 'Submit Order to Factory'),
        ),
      ],
    );
  }
}

class _OrdersHistoryTab extends StatelessWidget {
  final List<dynamic> orders;
  final List<Map<String, dynamic>> offlineQueue;
  final VoidCallback onSync;
  final VoidCallback onClearQueue;

  const _OrdersHistoryTab({
    required this.orders,
    required this.offlineQueue,
    required this.onSync,
    required this.onClearQueue,
  });

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        if (offlineQueue.isNotEmpty)
          Card(
            color: Colors.amber.shade50,
            child: ListTile(
              title: Text('${offlineQueue.length} Offline Draft(s) Pending Sync'),
              trailing: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  TextButton(onPressed: onSync, child: const Text('Sync Now')),
                  IconButton(
                    onPressed: onClearQueue,
                    icon: const Icon(Icons.delete_outline, color: Colors.red),
                    tooltip: 'Clear stale drafts',
                  ),
                ],
              ),
            ),
          ),
        ...orders.map((o) => Card(
              child: ListTile(
                title: Text('${o['orderNumber']} — ${o['customerName']}'),
                subtitle: Text('Total: ₹${o['estimatedTotalRupees']} • Status: ${o['status']}'),
                trailing: o['hasStockShortage'] == true
                    ? const Chip(label: Text('Shortage', style: TextStyle(fontSize: 11)))
                    : null,
              ),
            )),
        if (orders.isEmpty && offlineQueue.isEmpty)
          const Padding(
            padding: EdgeInsets.all(24),
            child: Center(child: Text('No orders placed yet.', style: TextStyle(color: Colors.grey))),
          ),
      ],
    );
  }
}

class _CustomersTab extends StatelessWidget {
  final List<dynamic> customers;
  const _CustomersTab({required this.customers});

  @override
  Widget build(BuildContext context) {
    if (customers.isEmpty) {
      return const Center(child: Text('No customers loaded.', style: TextStyle(color: Colors.grey)));
    }
    return ListView.builder(
      padding: const EdgeInsets.all(16),
      itemCount: customers.length,
      itemBuilder: (_, idx) {
        final c = customers[idx];
        return Card(
          child: ListTile(
            title: Text(c['name']),
            subtitle: Text('${c['customerType']} • ${c['state']}'),
            trailing: Text(c['phone'] ?? ''),
          ),
        );
      },
    );
  }
}
