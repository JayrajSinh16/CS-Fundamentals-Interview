# Web Crawler - Low Level Design (Part 1: Core Architecture)

A comprehensive Low-Level Design for a scalable, distributed web crawler system capable of crawling billions of web pages efficiently while respecting robots.txt and implementing politeness policies.

## 🎯 System Overview

### Core Requirements
- **Scalability**: Handle billions of web pages
- **Politeness**: Respect robots.txt and implement delays
- **Fault Tolerance**: Handle failures gracefully
- **Duplicate Detection**: Avoid crawling same content
- **Priority Management**: Crawl important pages first
- **Real-time Processing**: Support incremental crawling

### High-Level Architecture
```mermaid
graph TB
    subgraph "Web Crawler System"
        LB[Load Balancer]
        API[API Gateway]
        
        subgraph "Core Services"
            CM[Crawler Manager]
            US[URL Service]
            PS[Parser Service]
            CS[Content Service]
        end
        
        subgraph "Worker Nodes"
            W1[Worker 1]
            W2[Worker 2]
            W3[Worker N]
        end
        
        subgraph "Storage Layer"
            DB[(PostgreSQL)]
            CACHE[(Redis)]
            BLOB[(Blob Storage)]
            QUEUE[(Message Queue)]
        end
        
        subgraph "External Services"
            ML[ML Service]
            ES[Elasticsearch]
            MON[Monitoring]
        end
    end
    
    Internet --> LB
    LB --> API
    API --> CM
    CM --> US
    CM --> W1
    CM --> W2
    CM --> W3
    
    W1 --> PS
    W2 --> PS
    W3 --> PS
    
    PS --> CS
    US --> DB
    US --> CACHE
    CS --> BLOB
    CM --> QUEUE
    
    CS --> ML
    CS --> ES
    PS --> MON
    
    style CM fill:#e1f5fe
    style US fill:#f3e5f5
    style PS fill:#e8f5e8
    style CS fill:#fff3e0
```

## 🏗️ Detailed Component Design

### 1. URL Management System

#### URL Model
```java
@Entity
@Table(name = "urls")
public class Url {
    @Id
    private String urlId;
    
    @Column(nullable = false, unique = true)
    private String url;
    
    @Enumerated(EnumType.STRING)
    private CrawlStatus status;
    
    @Column(name = "priority")
    private Integer priority;
    
    @Column(name = "depth")
    private Integer depth;
    
    @Column(name = "last_crawled")
    private LocalDateTime lastCrawled;
    
    @Column(name = "next_crawl_time")
    private LocalDateTime nextCrawlTime;
    
    @Column(name = "retry_count")
    private Integer retryCount;
    
    @Column(name = "domain")
    private String domain;
    
    @Column(name = "content_hash")
    private String contentHash;
    
    @Column(name = "created_at")
    private LocalDateTime createdAt;
    
    @Column(name = "updated_at")
    private LocalDateTime updatedAt;
    
    // Constructors, getters, setters
    public Url() {}
    
    public Url(String url, Integer priority, Integer depth) {
        this.urlId = generateUrlId(url);
        this.url = url;
        this.priority = priority;
        this.depth = depth;
        this.status = CrawlStatus.PENDING;
        this.retryCount = 0;
        this.createdAt = LocalDateTime.now();
        this.updatedAt = LocalDateTime.now();
        this.domain = extractDomain(url);
    }
    
    private String generateUrlId(String url) {
        return DigestUtils.sha256Hex(url);
    }
    
    private String extractDomain(String url) {
        try {
            URI uri = new URI(url);
            return uri.getHost();
        } catch (URISyntaxException e) {
            return "unknown";
        }
    }
}

enum CrawlStatus {
    PENDING, IN_PROGRESS, COMPLETED, FAILED, BLOCKED, DUPLICATE
}
```

#### URL Service Implementation
```java
@Service
@Transactional
public class UrlService {
    
    @Autowired
    private UrlRepository urlRepository;
    
    @Autowired
    private RedisTemplate<String, Object> redisTemplate;
    
    @Autowired
    private BloomFilter<String> urlBloomFilter;
    
    @Autowired
    private PolitenessManager politenessManager;
    
    private static final String URL_QUEUE_KEY = "url_queue:";
    private static final String URL_PROCESSING_KEY = "url_processing:";
    private static final int LOWEST_PRIORITY = 5; // priorities run from 1 (highest) to 5
    
    public void addUrls(List<String> urls, Integer priority, Integer depth) {
        List<Url> validUrls = new ArrayList<>();
        
        for (String urlStr : urls) {
            if (isValidUrl(urlStr) && !isDuplicate(urlStr)) {
                Url url = new Url(urlStr, priority, depth);
                validUrls.add(url);
                
                // Add to bloom filter for fast duplicate detection
                urlBloomFilter.put(urlStr);
                
                // Add to priority queue
                addToPriorityQueue(url);
            }
        }
        
        if (!validUrls.isEmpty()) {
            urlRepository.saveAll(validUrls);
        }
    }
    
    public List<Url> getUrlsForCrawling(String workerId, int batchSize) {
        List<Url> urls = new ArrayList<>();
        
        // Get URLs from priority queue considering politeness
        for (int i = 0; i < batchSize; i++) {
            Url url = getNextPoliteUrl(workerId);
            if (url != null) {
                url.setStatus(CrawlStatus.IN_PROGRESS);
                urls.add(url);
                
                // Mark as processing
                markAsProcessing(url, workerId);
            }
        }
        
        if (!urls.isEmpty()) {
            urlRepository.saveAll(urls);
        }
        
        return urls;
    }
    
    private Url getNextPoliteUrl(String workerId) {
        // Check different priority queues
        for (int priority = 1; priority <= LOWEST_PRIORITY; priority++) {
            String queueKey = URL_QUEUE_KEY + priority;
            
            // Look at each queued URL at most once per call: re-queued URLs go back on the
            // other end, so an unbounded loop would spin forever if no domain is ready
            Long queueLength = redisTemplate.opsForList().size(queueKey);
            for (long checked = 0; queueLength != null && checked < queueLength; checked++) {
                String urlData = (String) redisTemplate.opsForList().rightPop(queueKey);
                
                if (urlData == null) break;
                
                Url url = parseUrlData(urlData);
                
                // Check robots.txt for this URL's path and the politeness constraints
                if (politenessManager.canCrawlDomain(url.getDomain(), robotsPath(url.getUrl()))) {
                    politenessManager.recordCrawlAttempt(url.getDomain());
                    return url;
                } else {
                    // Re-queue for later
                    addToPriorityQueue(url);
                }
            }
        }
        
        return null;
    }
    
    private String robotsPath(String urlStr) {
        // robots.txt rules are matched against the URL's path and query
        URI uri = URI.create(urlStr);
        String path = (uri.getRawPath() == null || uri.getRawPath().isEmpty()) ? "/" : uri.getRawPath();
        return uri.getRawQuery() == null ? path : path + "?" + uri.getRawQuery();
    }
    
    private boolean isDuplicate(String url) {
        // First check bloom filter (fast)
        if (!urlBloomFilter.mightContain(url)) {
            return false;
        }
        
        // Then check cache
        String cacheKey = "url_exists:" + DigestUtils.sha256Hex(url);
        Boolean exists = (Boolean) redisTemplate.opsForValue().get(cacheKey);
        
        if (exists != null) {
            return exists;
        }
        
        // Finally check database
        boolean duplicate = urlRepository.existsByUrl(url);
        
        // Cache the result
        redisTemplate.opsForValue().set(cacheKey, duplicate, Duration.ofHours(1));
        
        return duplicate;
    }
    
    private void addToPriorityQueue(Url url) {
        String queueKey = URL_QUEUE_KEY + url.getPriority();
        String urlData = serializeUrl(url);
        redisTemplate.opsForList().leftPush(queueKey, urlData);
    }
    
    private void markAsProcessing(Url url, String workerId) {
        String processingKey = URL_PROCESSING_KEY + workerId;
        redisTemplate.opsForSet().add(processingKey, url.getUrlId());
        redisTemplate.expire(processingKey, Duration.ofMinutes(30));
    }
    
    public void updateCrawlStatus(String urlId, CrawlStatus status, 
                                 String contentHash, List<String> extractedUrls) {
        Optional<Url> urlOpt = urlRepository.findByUrlId(urlId);
        
        if (urlOpt.isPresent()) {
            Url url = urlOpt.get();
            politenessManager.releaseCrawlSlot(url.getDomain()); // the crawl of this URL has finished
            url.setStatus(status);
            url.setLastCrawled(LocalDateTime.now());
            url.setContentHash(contentHash);
            url.setUpdatedAt(LocalDateTime.now());
            
            if (status == CrawlStatus.COMPLETED) {
                calculateNextCrawlTime(url);
                
                // Add extracted URLs for crawling
                if (extractedUrls != null && !extractedUrls.isEmpty()) {
                    // Cap at the lowest priority: queues above it are never read
                    int childPriority = Math.min(url.getPriority() + 1, LOWEST_PRIORITY);
                    addUrls(extractedUrls, childPriority, url.getDepth() + 1);
                }
            } else if (status == CrawlStatus.FAILED) {
                handleFailedUrl(url);
            }
            
            urlRepository.save(url);
        }
    }
    
    private void calculateNextCrawlTime(Url url) {
        // Calculate next crawl time based on content change frequency
        Duration interval = Duration.ofDays(7); // Default weekly
        
        // Adjust based on domain popularity and change frequency
        if (isHighPriorityDomain(url.getDomain())) {
            interval = Duration.ofDays(1);
        } else if (isNewsWebsite(url.getDomain())) {
            interval = Duration.ofHours(6);
        }
        
        url.setNextCrawlTime(LocalDateTime.now().plus(interval));
    }
    
    private void handleFailedUrl(Url url) {
        url.setRetryCount(url.getRetryCount() + 1);
        
        if (url.getRetryCount() < 3) {
            // Schedule for retry with exponential backoff
            LocalDateTime retryTime = LocalDateTime.now()
                .plusMinutes((long) Math.pow(2, url.getRetryCount()) * 10);
            url.setNextCrawlTime(retryTime);
            url.setStatus(CrawlStatus.PENDING);
        }
    }
}
```

### 2. Politeness Manager

#### Implementation
```java
@Component
public class PolitenessManager {
    
    @Autowired
    private RedisTemplate<String, Object> redisTemplate;
    
    @Autowired
    private RobotsTxtCache robotsTxtCache;
    
    private static final String DOMAIN_LAST_CRAWL_KEY = "domain_last_crawl:";
    private static final String DOMAIN_IN_FLIGHT_KEY = "domain_in_flight:";
    private static final int DEFAULT_CRAWL_DELAY_SECONDS = 1;
    private static final int MAX_CONCURRENT_REQUESTS_PER_DOMAIN = 2;
    
    public boolean canCrawlDomain(String domain, String path) {
        // Check robots.txt for this URL's path, not just the site root
        if (!robotsTxtCache.isAllowed(domain, path)) {
            return false;
        }
        
        // Check time-based politeness
        if (!respectsCrawlDelay(domain)) {
            return false;
        }
        
        // Claim a concurrent request slot; the caller releases it with releaseCrawlSlot
        if (!tryAcquireCrawlSlot(domain)) {
            return false;
        }
        
        return true;
    }
    
    public void recordCrawlAttempt(String domain) {
        String lastCrawlKey = DOMAIN_LAST_CRAWL_KEY + domain;
        
        long currentTime = System.currentTimeMillis();
        redisTemplate.opsForValue().set(lastCrawlKey, currentTime);
    }
    
    public void releaseCrawlSlot(String domain) {
        redisTemplate.opsForValue().decrement(DOMAIN_IN_FLIGHT_KEY + domain);
    }
    
    private boolean respectsCrawlDelay(String domain) {
        String lastCrawlKey = DOMAIN_LAST_CRAWL_KEY + domain;
        Long lastCrawlTime = (Long) redisTemplate.opsForValue().get(lastCrawlKey);
        
        if (lastCrawlTime == null) {
            return true;
        }
        
        int crawlDelay = robotsTxtCache.getCrawlDelay(domain);
        if (crawlDelay == -1) {
            crawlDelay = DEFAULT_CRAWL_DELAY_SECONDS;
        }
        
        long timeSinceLastCrawl = System.currentTimeMillis() - lastCrawlTime;
        return timeSinceLastCrawl >= (crawlDelay * 1000);
    }
    
    private boolean tryAcquireCrawlSlot(String domain) {
        // The counter holds fetches in progress: INCR is atomic, so two workers cannot
        // both take the last free slot, and releaseCrawlSlot decrements it when a fetch ends
        String inFlightKey = DOMAIN_IN_FLIGHT_KEY + domain;
        Long inFlight = redisTemplate.opsForValue().increment(inFlightKey);
        redisTemplate.expire(inFlightKey, Duration.ofMinutes(10)); // resets slots leaked by crashed workers
        
        if (inFlight != null && inFlight > MAX_CONCURRENT_REQUESTS_PER_DOMAIN) {
            redisTemplate.opsForValue().decrement(inFlightKey);
            return false;
        }
        
        return true;
    }
}
```

### 3. Robots.txt Cache

#### Implementation
```java
@Component
public class RobotsTxtCache {
    
    @Autowired
    private RedisTemplate<String, Object> redisTemplate;
    
    @Autowired
    private WebClient webClient;
    
    private static final String ROBOTS_CACHE_KEY = "robots_txt:";
    private static final Duration CACHE_DURATION = Duration.ofHours(24);
    
    public boolean isAllowed(String domain, String path) {
        RobotsTxt robotsTxt = getRobotsTxt(domain);
        
        if (robotsTxt == null) {
            return true; // Allow if robots.txt not found
        }
        
        return robotsTxt.isAllowed("*", path);
    }
    
    public int getCrawlDelay(String domain) {
        RobotsTxt robotsTxt = getRobotsTxt(domain);
        
        if (robotsTxt != null) {
            return robotsTxt.getCrawlDelay("*");
        }
        
        return -1; // No specific delay
    }
    
    private RobotsTxt getRobotsTxt(String domain) {
        String cacheKey = ROBOTS_CACHE_KEY + domain;
        RobotsTxt cached = (RobotsTxt) redisTemplate.opsForValue().get(cacheKey);
        
        if (cached != null) {
            return cached;
        }
        
        // Fetch robots.txt (status handling follows RFC 9309)
        RobotsTxt robotsTxt;
        Duration cacheDuration = CACHE_DURATION;
        try {
            String robotsUrl = "https://" + domain + "/robots.txt";
            String content = webClient.get()
                .uri(robotsUrl)
                .retrieve()
                .bodyToMono(String.class)
                .timeout(Duration.ofSeconds(5))
                .block();
            
            robotsTxt = parseRobotsTxt(content != null ? content : "");
            
        } catch (WebClientResponseException e) {
            if (e.getStatusCode().is4xxClientError()) {
                // 4xx ("unavailable"): the crawler may access any URL on the site
                robotsTxt = RobotsTxt.allowAll();
            } else {
                // 5xx ("unreachable"): assume complete disallow and try again soon
                robotsTxt = RobotsTxt.disallowAll();
                cacheDuration = Duration.ofMinutes(30);
            }
        } catch (Exception e) {
            // Network error or timeout ("unreachable"): assume complete disallow and try again soon
            robotsTxt = RobotsTxt.disallowAll();
            cacheDuration = Duration.ofMinutes(30);
        }
        
        // Cache the result
        redisTemplate.opsForValue().set(cacheKey, robotsTxt, cacheDuration);
        
        return robotsTxt;
    }
    
    private RobotsTxt parseRobotsTxt(String content) {
        RobotsTxt robotsTxt = new RobotsTxt();
        
        String[] lines = content.split("\n");
        String currentUserAgent = null;
        
        for (String line : lines) {
            line = line.trim();
            
            if (line.startsWith("User-agent:")) {
                currentUserAgent = line.substring(11).trim();
            } else if (line.startsWith("Disallow:") && currentUserAgent != null) {
                String path = line.substring(9).trim();
                robotsTxt.addDisallowRule(currentUserAgent, path);
            } else if (line.startsWith("Allow:") && currentUserAgent != null) {
                String path = line.substring(6).trim();
                robotsTxt.addAllowRule(currentUserAgent, path);
            } else if (line.startsWith("Crawl-delay:") && currentUserAgent != null) {
                try {
                    int delay = Integer.parseInt(line.substring(12).trim());
                    robotsTxt.setCrawlDelay(currentUserAgent, delay);
                } catch (NumberFormatException e) {
                    // Ignore invalid delay
                }
            }
        }
        
        return robotsTxt;
    }
}

class RobotsTxt {
    private Map<String, List<String>> disallowRules = new HashMap<>();
    private Map<String, List<String>> allowRules = new HashMap<>();
    private Map<String, Integer> crawlDelays = new HashMap<>();
    
    static RobotsTxt allowAll() {
        return new RobotsTxt(); // No rules: every path is allowed
    }
    
    static RobotsTxt disallowAll() {
        RobotsTxt robotsTxt = new RobotsTxt();
        robotsTxt.addDisallowRule("*", "/");
        return robotsTxt;
    }
    
    public void addDisallowRule(String userAgent, String path) {
        disallowRules.computeIfAbsent(userAgent, k -> new ArrayList<>()).add(path);
    }
    
    public void addAllowRule(String userAgent, String path) {
        allowRules.computeIfAbsent(userAgent, k -> new ArrayList<>()).add(path);
    }
    
    public void setCrawlDelay(String userAgent, int delay) {
        crawlDelays.put(userAgent, delay);
    }
    
    public boolean isAllowed(String userAgent, String path) {
        // Use the group for this user agent if there is one, otherwise the "*" group
        boolean hasOwnGroup = disallowRules.containsKey(userAgent) || allowRules.containsKey(userAgent);
        return checkRules(hasOwnGroup ? userAgent : "*", path);
    }
    
    private boolean checkRules(String userAgent, String path) {
        // RFC 9309: the longest matching rule wins, and Allow wins a tie.
        // (This sketch matches plain prefixes; it does not handle the * and $ wildcards.)
        int longestAllow = longestMatch(allowRules.get(userAgent), path);
        int longestDisallow = longestMatch(disallowRules.get(userAgent), path);
        
        return longestDisallow < 0 || longestAllow >= longestDisallow; // Default allow
    }
    
    private int longestMatch(List<String> patterns, String path) {
        int longest = -1;
        if (patterns != null) {
            for (String pattern : patterns) {
                // An empty rule such as "Disallow:" matches nothing
                if (!pattern.isEmpty() && path.startsWith(pattern)) {
                    longest = Math.max(longest, pattern.length());
                }
            }
        }
        return longest;
    }
    
    public int getCrawlDelay(String userAgent) {
        Integer delay = crawlDelays.get(userAgent);
        if (delay != null) {
            return delay;
        }
        
        return crawlDelays.getOrDefault("*", -1);
    }
}
```

## 🔄 Crawler Worker Architecture

### Worker Component Flow
```mermaid
sequenceDiagram
    participant CM as Crawler Manager
    participant W as Worker
    participant US as URL Service
    participant HC as HTTP Client
    participant PS as Parser Service
    participant CS as Content Service
    
    CM->>W: Start Crawling Job
    W->>US: Request URLs Batch
    US->>W: Return URL List
    
    loop For Each URL
        W->>HC: Fetch Page Content
        HC->>W: Return HTML/Content
        W->>PS: Parse Content
        PS->>W: Return Parsed Data
        W->>CS: Store Content
        W->>US: Update URL Status
    end
    
    W->>CM: Report Job Completion
```

### Crawler Worker Implementation
```java
@Component
public class CrawlerWorker {
    
    @Autowired
    private UrlService urlService;
    
    @Autowired
    private HttpClientService httpClientService;
    
    @Autowired
    private ParserService parserService;
    
    @Autowired
    private ContentService contentService;
    
    @Autowired
    private PolitenessManager politenessManager;
    
    private final String workerId;
    private final ExecutorService executorService;
    private volatile boolean isRunning = false;
    
    public CrawlerWorker() {
        this.workerId = UUID.randomUUID().toString();
        this.executorService = Executors.newFixedThreadPool(10);
    }
    
    @PostConstruct
    public void startCrawling() {
        isRunning = true;
        
        // Start multiple crawler threads
        for (int i = 0; i < 5; i++) {
            executorService.submit(this::crawlWorkerLoop);
        }
    }
    
    @PreDestroy
    public void stopCrawling() {
        isRunning = false;
        executorService.shutdown();
        
        try {
            if (!executorService.awaitTermination(30, TimeUnit.SECONDS)) {
                executorService.shutdownNow();
            }
        } catch (InterruptedException e) {
            executorService.shutdownNow();
        }
    }
    
    private void crawlWorkerLoop() {
        while (isRunning) {
            try {
                // Get batch of URLs to crawl
                List<Url> urls = urlService.getUrlsForCrawling(workerId, 10);
                
                if (urls.isEmpty()) {
                    Thread.sleep(5000); // Wait if no URLs available
                    continue;
                }
                
                // Process URLs in parallel
                List<CompletableFuture<Void>> futures = urls.stream()
                    .map(url -> CompletableFuture.runAsync(() -> processUrl(url), executorService))
                    .collect(Collectors.toList());
                
                // Wait for all to complete
                CompletableFuture.allOf(futures.toArray(new CompletableFuture[0]))
                    .get(60, TimeUnit.SECONDS);
                    
            } catch (Exception e) {
                log.error("Error in crawler worker loop", e);
                
                try {
                    Thread.sleep(10000); // Back off on error
                } catch (InterruptedException ie) {
                    Thread.currentThread().interrupt();
                    break;
                }
            }
        }
    }
    
    private void processUrl(Url url) {
        String urlId = url.getUrlId();
        String urlString = url.getUrl();
        
        try {
            log.info("Crawling URL: {}", urlString);
            
            // Fetch page content
            CrawlResult result = httpClientService.fetchPage(urlString);
            
            if (result.isSuccessful()) {
                // Parse content
                ParsedContent parsed = parserService.parseContent(urlString, result);
                
                // Store content
                String contentId = contentService.storeContent(
                    urlString, parsed.getContent(), parsed.getMetadata());
                
                // Calculate content hash for duplicate detection
                String contentHash = DigestUtils.sha256Hex(parsed.getContent());
                
                // Update URL status
                urlService.updateCrawlStatus(
                    urlId, 
                    CrawlStatus.COMPLETED, 
                    contentHash, 
                    parsed.getExtractedUrls()
                );
                
                log.info("Successfully crawled: {}", urlString);
                
            } else {
                handleCrawlFailure(urlId, result.getErrorMessage());
            }
            
        } catch (Exception e) {
            log.error("Error processing URL: " + urlString, e);
            handleCrawlFailure(urlId, e.getMessage());
        }
    }
    
    private void handleCrawlFailure(String urlId, String errorMessage) {
        urlService.updateCrawlStatus(urlId, CrawlStatus.FAILED, null, null);
        
        // Log failure for monitoring
        log.warn("Failed to crawl URL: {} - Error: {}", urlId, errorMessage);
    }
}
```

## 🎯 Interview Questions & Answers

### Q: How would you design a distributed web crawler?
**Answer framework:**

1. **Clarify:** scope (the whole web or a set of sites), pages per day or month, content types, how often pages are recrawled and what the stored pages are used for.
2. **Pipeline:** seed URLs go into a URL frontier; fetchers take URLs, resolve DNS through a cache, download pages and pass them to parsers that extract text and links.
3. **URL filter:** normalize each extracted link and check a URL-seen store before adding it to the frontier; a Bloom filter saves memory, but its false positives mean a few new URLs are never fetched.
4. **Partitioning:** assign each host to one worker by hashing the hostname, so that worker owns the host's queue and politeness timer and no cross-worker coordination is needed per request.
5. **Storage:** write raw pages to blob storage and URL state and metadata to a database, and persist the frontier so a crashed worker can resume.
6. **Trade-off:** host-based partitioning keeps politeness simple, but a few very large sites can overload the workers that own them, so those hosts may need dedicated workers.

### Q: How does a URL frontier balance priority and politeness?
**Answer:** A common design, described for the Mercator crawler, uses two layers of queues: front queues ordered by priority and back queues that each hold URLs for a single host. A prioritizer places each URL in a front queue by importance, for example link-based rank or how often the page changes. A router moves URLs from the front queues into the back queue for their host, and a min-heap keyed by each host's next allowed fetch time tells a fetcher which host it may contact next. After each fetch, the host's next allowed time moves forward by a delay, often a multiple of the last response time.

### Q: How should a crawler interpret robots.txt?
**Answer:** Fetch /robots.txt for each host (scheme, host and port) before crawling it, apply the group for your crawler's user agent, and let the most specific matching rule decide. Under RFC 9309 the longest matching Allow or Disallow path wins, Allow wins a tie, and the `User-agent: *` group applies only when no group names your crawler. A 4xx response means no restrictions, but a 5xx response or network failure means you should assume everything is disallowed. Cache the file, typically for no more than 24 hours. Crawl-delay is a non-standard extension that some crawlers honour and others ignore.

### Q: Exact hashing or SimHash: when would you use each to detect duplicate pages?
**Answer:** Use an exact hash to catch identical copies and SimHash (or MinHash) to catch near-duplicates that differ only in ads, dates or navigation. An exact fingerprint of the normalized text, such as a 64-bit hash or SHA-256, is cheap to compute and needs one lookup, but changing a single character changes it completely. SimHash gives similar documents fingerprints that differ in only a few bits, so pages within a small Hamming distance (for example 3 of 64 bits) count as duplicates; finding them needs extra index tables, which costs memory and CPU. Many crawlers run the exact check first and the near-duplicate check second.

### Q: What are crawler traps, and how do you avoid them?
**Answer:** A crawler trap is a site structure that produces an endless supply of distinct URLs, such as a calendar with a "next month" link that never ends, session IDs in URLs, endless combinations of filter parameters, or relative links that keep nesting paths. Traps waste crawl budget and can stall a host's queue. Defences include a maximum URL length and path depth, a per-host page budget, stripping known session and tracking parameters, spotting repeated path segments, and skipping pages whose content hash has already been seen. Some traps are deliberate, so the per-host budget is the safety net for whatever pattern rules miss.

### Q: How would you estimate the resources needed to crawl one billion pages a month?
**Answer framework:**

1. **State assumptions:** 1 billion pages per month, 100 KB per page on average, about 1 second per fetch including DNS and connection setup, and a 2× peak factor. These are round numbers for the exercise, not measured figures.
2. **Fetch rate:** a month is about 2.6 million seconds, so 1,000,000,000 / 2,600,000 is about 385 pages per second on average and roughly 800 at peak.
3. **Bandwidth:** 385 pages/s × 100 KB is about 38.5 MB/s, or roughly 310 Mbit/s on average before compression.
4. **Concurrency:** by Little's law, requests in flight = rate × latency, so about 385 × 1 s, or 400 open connections, rising to about 800 at peak; with one connection per host, hundreds of distinct hosts must be active at once.
5. **Storage:** 1 billion × 100 KB = 100 TB of raw HTML per month before compression and replication. The URL-seen set is small by comparison: a Bloom filter with a 1% false-positive rate needs about 9.6 bits per URL, roughly 1.2 GB for a billion URLs.
6. **Conclusion:** network waits and politeness limits, more than CPU, usually cap throughput, so use asynchronous fetchers and spread the frontier across many hosts.

[Continue to Part 2: Advanced Components & Implementation →](./web-crawler-implementation.md)

---
[← Back to Main Guide](./README.md) | [Next: Web Crawler Implementation →](./web-crawler-implementation.md)

**Related Topics:**
- [Microservices Architecture](./microservices.md) - Service decomposition patterns
- [Message Queues](./message-queues.md) - Asynchronous processing
- [Caching Strategies](./caching-strategies.md) - Performance optimization
- [Rate Limiting](./rate-limiting.md) - Traffic control mechanisms
