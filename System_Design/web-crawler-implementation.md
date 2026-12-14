# Web Crawler - Low Level Design (Part 2: Advanced Components & Implementation)

This document contains the advanced components, performance optimizations, and complete implementation details for the Web Crawler system.

## 🚀 HTTP Client Service

### Advanced HTTP Client Implementation
```java
@Service
public class HttpClientService {
    
    private static final int MAX_CONTENT_BYTES = 10 * 1024 * 1024; // 10MB
    
    private final WebClient webClient;
    private final CircuitBreakerRegistry circuitBreakerRegistry;
    private final MeterRegistry meterRegistry;
    
    @Autowired
    public HttpClientService(WebClient.Builder webClientBuilder, 
                           CircuitBreakerRegistry circuitBreakerRegistry,
                           MeterRegistry meterRegistry) {
        
        this.webClient = webClientBuilder
            .codecs(configurer -> configurer.defaultCodecs().maxInMemorySize(MAX_CONTENT_BYTES))
            .build();
            
        this.circuitBreakerRegistry = circuitBreakerRegistry;
        this.meterRegistry = meterRegistry;
    }
    
    public CrawlResult fetchPage(String url) {
        Timer.Sample sample = Timer.start(meterRegistry);
        // One breaker per domain (the registry creates it on first use), so failures
        // on one site do not block fetches from every other site
        CircuitBreaker circuitBreaker = circuitBreakerRegistry.circuitBreaker("http-client-" + getDomain(url));
        
        try {
            return circuitBreaker.executeSupplier(() -> {
                return doFetchPage(url);
            });
        } finally {
            sample.stop(Timer.builder("http.request.duration")
                .tag("url", getDomain(url))
                .register(meterRegistry));
        }
    }
    
    private CrawlResult doFetchPage(String url) {
        try {
            // Check URL validity
            if (!isValidUrl(url)) {
                return CrawlResult.failure("Invalid URL format");
            }
            
            // Perform HTTP request with retry logic
            WebClient.ResponseSpec responseSpec = webClient
                .get()
                .uri(url)
                .headers(headers -> {
                    headers.set("User-Agent", "WebCrawler/1.0 (+http://example.com/bot)");
                    headers.set("Accept", "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8");
                    headers.set("Accept-Language", "en-US,en;q=0.5");
                    headers.set("Accept-Encoding", "gzip, deflate");
                    headers.set("Connection", "keep-alive");
                })
                .retrieve();
            
            // Handle different response status codes
            return responseSpec
                .onStatus(HttpStatus::is4xxClientError, clientResponse -> {
                    return Mono.error(new CrawlException("Client error: " + clientResponse.statusCode()));
                })
                .onStatus(HttpStatus::is5xxServerError, clientResponse -> {
                    return Mono.error(new CrawlException("Server error: " + clientResponse.statusCode()));
                })
                .toEntity(byte[].class) // raw bytes: binary types such as PDF must not be decoded as text
                .timeout(Duration.ofSeconds(30))
                .retryWhen(Retry.backoff(3, Duration.ofSeconds(1))
                    .filter(throwable -> !(throwable instanceof CrawlException) && !isTooLarge(throwable)))
                .map(responseEntity -> {
                    byte[] body = responseEntity.getBody();
                    String contentType = getContentType(responseEntity.getHeaders());
                    
                    return CrawlResult.success(body, contentType);
                })
                // The codec stops reading at MAX_CONTENT_BYTES instead of buffering the whole body
                .onErrorResume(HttpClientService::isTooLarge,
                    e -> Mono.just(CrawlResult.failure("Content too large")))
                .block();
                
        } catch (Exception e) {
            return CrawlResult.failure("Error fetching page: " + e.getMessage());
        }
    }
    
    private static boolean isTooLarge(Throwable e) {
        // WebClient may wrap the codec's DataBufferLimitException in a WebClientResponseException
        return e instanceof DataBufferLimitException || e.getCause() instanceof DataBufferLimitException;
    }
    
    private boolean isValidUrl(String url) {
        try {
            URI uri = new URI(url);
            String scheme = uri.getScheme();
            return "http".equals(scheme) || "https".equals(scheme);
        } catch (URISyntaxException e) {
            return false;
        }
    }
    
    private String getContentType(HttpHeaders headers) {
        List<String> contentTypes = headers.get("Content-Type");
        if (contentTypes != null && !contentTypes.isEmpty()) {
            return contentTypes.get(0);
        }
        return "text/html";
    }
    
    private String getDomain(String url) {
        try {
            return new URI(url).getHost();
        } catch (URISyntaxException e) {
            return "unknown";
        }
    }
}

class CrawlResult {
    private final boolean successful;
    private final byte[] body;
    private final String contentType;
    private final String errorMessage;
    
    private CrawlResult(boolean successful, byte[] body, String contentType, String errorMessage) {
        this.successful = successful;
        this.body = body;
        this.contentType = contentType;
        this.errorMessage = errorMessage;
    }
    
    public static CrawlResult success(byte[] body, String contentType) {
        return new CrawlResult(true, body, contentType, null);
    }
    
    public static CrawlResult failure(String errorMessage) {
        return new CrawlResult(false, null, null, errorMessage);
    }
    
    // Getters
    public boolean isSuccessful() { return successful; }
    public byte[] getBody() { return body; }
    public String getContentType() { return contentType; }
    
    // Text view of the body, decoded with the charset from Content-Type (UTF-8 if none)
    public String getContent() {
        if (body == null) {
            return null;
        }
        Charset charset = StandardCharsets.UTF_8;
        try {
            MediaType mediaType = MediaType.parseMediaType(contentType);
            if (mediaType.getCharset() != null) {
                charset = mediaType.getCharset();
            }
        } catch (Exception e) {
            // Missing or malformed Content-Type: keep UTF-8
        }
        return new String(body, charset);
    }
    public String getErrorMessage() { return errorMessage; }
}
```

## 🔍 Parser Service

### Content Parser Implementation
```java
@Service
public class ParserService {
    
    @Autowired
    private LinkExtractor linkExtractor;
    
    @Autowired
    private ContentExtractor contentExtractor;
    
    @Autowired
    private MetadataExtractor metadataExtractor;
    
    public ParsedContent parseContent(String url, CrawlResult result) {
        String contentType = result.getContentType();
        try {
            if (isHtmlContent(contentType)) {
                return parseHtmlContent(url, result.getContent());
            } else if (isPdfContent(contentType)) {
                return parsePdfContent(url, result.getBody()); // binary: parse the raw bytes
            } else if (isTextContent(contentType)) {
                return parseTextContent(url, result.getContent());
            } else {
                return ParsedContent.empty(url);
            }
        } catch (Exception e) {
            log.error("Error parsing content for URL: " + url, e);
            return ParsedContent.empty(url);
        }
    }
    
    private ParsedContent parseHtmlContent(String baseUrl, String htmlContent) {
        Document document = Jsoup.parse(htmlContent, baseUrl);
        
        // Extract text content
        String textContent = contentExtractor.extractText(document);
        
        // Extract links
        List<String> extractedUrls = linkExtractor.extractLinks(document, baseUrl);
        
        // Extract metadata
        Map<String, Object> metadata = metadataExtractor.extractMetadata(document);
        metadata.put("content_type", "text/html");
        metadata.put("word_count", countWords(textContent));
        metadata.put("link_count", extractedUrls.size());
        
        return new ParsedContent(baseUrl, textContent, extractedUrls, metadata);
    }
    
    private ParsedContent parsePdfContent(String url, byte[] pdfBytes) {
        // Implement PDF parsing using Apache PDFBox
        try {
            PDDocument document = PDDocument.load(pdfBytes);
            PDFTextStripper stripper = new PDFTextStripper();
            String textContent = stripper.getText(document);
            
            Map<String, Object> metadata = new HashMap<>();
            metadata.put("content_type", "application/pdf");
            metadata.put("page_count", document.getNumberOfPages());
            metadata.put("word_count", countWords(textContent));
            
            document.close();
            
            return new ParsedContent(url, textContent, Collections.emptyList(), metadata);
            
        } catch (Exception e) {
            log.error("Error parsing PDF content", e);
            return ParsedContent.empty(url);
        }
    }
    
    private ParsedContent parseTextContent(String url, String content) {
        Map<String, Object> metadata = new HashMap<>();
        metadata.put("content_type", "text/plain");
        metadata.put("word_count", countWords(content));
        
        return new ParsedContent(url, content, Collections.emptyList(), metadata);
    }
    
    private boolean isHtmlContent(String contentType) {
        return contentType != null && 
               (contentType.contains("text/html") || contentType.contains("application/xhtml"));
    }
    
    private boolean isPdfContent(String contentType) {
        return contentType != null && contentType.contains("application/pdf");
    }
    
    private boolean isTextContent(String contentType) {
        return contentType != null && contentType.contains("text/plain");
    }
    
    private int countWords(String text) {
        if (text == null || text.trim().isEmpty()) {
            return 0;
        }
        return text.trim().split("\\s+").length;
    }
}

@Component
class LinkExtractor {
    
    private static final Set<String> EXCLUDED_EXTENSIONS = Set.of(
        ".css", ".js", ".jpg", ".jpeg", ".png", ".gif", ".pdf", ".doc", ".docx",
        ".zip", ".rar", ".exe", ".mp3", ".mp4", ".avi", ".mov"
    );
    
    public List<String> extractLinks(Document document, String baseUrl) {
        List<String> links = new ArrayList<>();
        
        // Extract all anchor links
        Elements linkElements = document.select("a[href]");
        
        for (Element link : linkElements) {
            // "page#section" is the same page as "page": drop the fragment, keep the link
            String href = stripFragment(link.attr("abs:href"));
            
            if (isValidLink(href, baseUrl)) {
                links.add(href);
            }
        }
        
        return links.stream()
                   .distinct()
                   .collect(Collectors.toList());
    }
    
    private String stripFragment(String href) {
        int hashIndex = href.indexOf('#');
        return hashIndex >= 0 ? href.substring(0, hashIndex) : href;
    }
    
    private boolean isValidLink(String url, String baseUrl) {
        if (url == null || url.isEmpty()) {
            return false;
        }
        
        try {
            URI uri = new URI(url);
            
            // Must be HTTP or HTTPS
            if (!"http".equals(uri.getScheme()) && !"https".equals(uri.getScheme())) {
                return false;
            }
            
            // Check for excluded file extensions
            String path = uri.getPath();
            if (path != null) {
                String lowerPath = path.toLowerCase();
                for (String extension : EXCLUDED_EXTENSIONS) {
                    if (lowerPath.endsWith(extension)) {
                        return false;
                    }
                }
            }
            
            // Avoid some query parameters
            if (uri.getQuery() != null && uri.getQuery().contains("print=")) {
                return false;
            }
            
            return true;
            
        } catch (URISyntaxException e) {
            return false;
        }
    }
}

@Component
class ContentExtractor {
    
    public String extractText(Document document) {
        // Remove script and style elements
        document.select("script, style, nav, footer, aside, .advertisement").remove();
        
        // Try to find main content area
        Element mainContent = findMainContent(document);
        
        if (mainContent != null) {
            return cleanText(mainContent.text());
        } else {
            return cleanText(document.body().text());
        }
    }
    
    private Element findMainContent(Document document) {
        // Try common main content selectors
        String[] selectors = {
            "main", "article", ".content", "#content", ".main-content", 
            "#main-content", ".post-content", ".entry-content"
        };
        
        for (String selector : selectors) {
            Elements elements = document.select(selector);
            if (!elements.isEmpty()) {
                return elements.first();
            }
        }
        
        // Fallback: find largest text block
        return findLargestTextBlock(document);
    }
    
    private Element findLargestTextBlock(Document document) {
        Elements allElements = document.select("div, p, article, section");
        
        Element largest = null;
        int maxTextLength = 0;
        
        for (Element element : allElements) {
            String text = element.ownText();
            if (text.length() > maxTextLength) {
                maxTextLength = text.length();
                largest = element;
            }
        }
        
        return largest;
    }
    
    private String cleanText(String text) {
        if (text == null) {
            return "";
        }
        
        // Normalize whitespace
        text = text.replaceAll("\\s+", " ");
        
        // Remove excessive punctuation
        text = text.replaceAll("[!]{2,}", "!");
        text = text.replaceAll("[?]{2,}", "?");
        
        return text.trim();
    }
}

@Component
class MetadataExtractor {
    
    public Map<String, Object> extractMetadata(Document document) {
        Map<String, Object> metadata = new HashMap<>();
        
        // Basic metadata
        metadata.put("title", extractTitle(document));
        metadata.put("description", extractDescription(document));
        metadata.put("keywords", extractKeywords(document));
        metadata.put("author", extractAuthor(document));
        metadata.put("publish_date", extractPublishDate(document));
        metadata.put("language", extractLanguage(document));
        
        // Open Graph metadata
        metadata.putAll(extractOpenGraphData(document));
        
        // Twitter Card metadata
        metadata.putAll(extractTwitterCardData(document));
        
        // Technical metadata
        metadata.put("canonical_url", extractCanonicalUrl(document));
        metadata.put("robots_meta", extractRobotsMeta(document));
        
        return metadata;
    }
    
    private String extractTitle(Document document) {
        Element titleElement = document.selectFirst("title");
        if (titleElement != null) {
            return titleElement.text().trim();
        }
        
        // Fallback to h1
        Element h1 = document.selectFirst("h1");
        return h1 != null ? h1.text().trim() : "";
    }
    
    private String extractDescription(Document document) {
        Element metaDesc = document.selectFirst("meta[name=description]");
        if (metaDesc != null) {
            return metaDesc.attr("content");
        }
        
        // Fallback to Open Graph description
        Element ogDesc = document.selectFirst("meta[property=og:description]");
        return ogDesc != null ? ogDesc.attr("content") : "";
    }
    
    private String extractKeywords(Document document) {
        Element metaKeywords = document.selectFirst("meta[name=keywords]");
        return metaKeywords != null ? metaKeywords.attr("content") : "";
    }
    
    private String extractAuthor(Document document) {
        Element metaAuthor = document.selectFirst("meta[name=author]");
        if (metaAuthor != null) {
            return metaAuthor.attr("content");
        }
        
        // Try other common author selectors
        String[] authorSelectors = {
            ".author", ".by-author", ".post-author", "[rel=author]"
        };
        
        for (String selector : authorSelectors) {
            Element authorElement = document.selectFirst(selector);
            if (authorElement != null) {
                return authorElement.text().trim();
            }
        }
        
        return "";
    }
    
    private String extractPublishDate(Document document) {
        // Try various date selectors
        String[] dateSelectors = {
            "meta[property=article:published_time]",
            "meta[name=publish_date]",
            "time[datetime]",
            ".publish-date",
            ".post-date"
        };
        
        for (String selector : dateSelectors) {
            Element dateElement = document.selectFirst(selector);
            if (dateElement != null) {
                String dateStr = dateElement.hasAttr("content") ? 
                    dateElement.attr("content") : dateElement.text();
                
                if (!dateStr.isEmpty()) {
                    return parseDate(dateStr);
                }
            }
        }
        
        return "";
    }
    
    private String parseDate(String dateStr) {
        // Implement date parsing logic
        try {
            // Try ISO format first
            LocalDateTime.parse(dateStr, DateTimeFormatter.ISO_DATE_TIME);
            return dateStr;
        } catch (Exception e) {
            // Try other common formats
            String[] patterns = {
                "yyyy-MM-dd", "MM/dd/yyyy", "dd/MM/yyyy", "MMM dd, yyyy"
            };
            
            for (String pattern : patterns) {
                try {
                    LocalDate.parse(dateStr, DateTimeFormatter.ofPattern(pattern));
                    return dateStr;
                } catch (Exception ignored) {
                    // Continue trying other patterns
                }
            }
        }
        
        return dateStr; // Return as-is if parsing fails
    }
    
    private String extractLanguage(Document document) {
        Element htmlElement = document.selectFirst("html");
        if (htmlElement != null && htmlElement.hasAttr("lang")) {
            return htmlElement.attr("lang");
        }
        
        Element metaLang = document.selectFirst("meta[http-equiv=content-language]");
        return metaLang != null ? metaLang.attr("content") : "en";
    }
    
    private Map<String, String> extractOpenGraphData(Document document) {
        Map<String, String> ogData = new HashMap<>();
        
        Elements ogElements = document.select("meta[property^=og:]");
        for (Element element : ogElements) {
            String property = element.attr("property");
            String content = element.attr("content");
            if (!content.isEmpty()) {
                ogData.put(property, content);
            }
        }
        
        return ogData;
    }
    
    private Map<String, String> extractTwitterCardData(Document document) {
        Map<String, String> twitterData = new HashMap<>();
        
        Elements twitterElements = document.select("meta[name^=twitter:]");
        for (Element element : twitterElements) {
            String name = element.attr("name");
            String content = element.attr("content");
            if (!content.isEmpty()) {
                twitterData.put(name, content);
            }
        }
        
        return twitterData;
    }
    
    private String extractCanonicalUrl(Document document) {
        Element canonical = document.selectFirst("link[rel=canonical]");
        return canonical != null ? canonical.attr("href") : "";
    }
    
    private String extractRobotsMeta(Document document) {
        Element robotsMeta = document.selectFirst("meta[name=robots]");
        return robotsMeta != null ? robotsMeta.attr("content") : "";
    }
}

class ParsedContent {
    private final String url;
    private final String content;
    private final List<String> extractedUrls;
    private final Map<String, Object> metadata;
    
    public ParsedContent(String url, String content, List<String> extractedUrls, 
                        Map<String, Object> metadata) {
        this.url = url;
        this.content = content;
        this.extractedUrls = extractedUrls != null ? extractedUrls : Collections.emptyList();
        this.metadata = metadata != null ? metadata : Collections.emptyMap();
    }
    
    public static ParsedContent empty(String url) {
        return new ParsedContent(url, "", Collections.emptyList(), Collections.emptyMap());
    }
    
    // Getters
    public String getUrl() { return url; }
    public String getContent() { return content; }
    public List<String> getExtractedUrls() { return extractedUrls; }
    public Map<String, Object> getMetadata() { return metadata; }
}
```

## 💾 Content Storage Service

### Content Service Implementation
```java
@Service
@Transactional
public class ContentService {
    
    @Autowired
    private ContentRepository contentRepository;
    
    @Autowired
    private BlobStorageService blobStorageService;
    
    @Autowired
    private ElasticsearchService elasticsearchService;
    
    @Autowired
    private DuplicateDetectionService duplicateDetectionService;
    
    public String storeContent(String url, String content, Map<String, Object> metadata) {
        try {
            // Check for duplicate content
            if (duplicateDetectionService.isDuplicate(content)) {
                log.info("Duplicate content detected for URL: {}", url);
                return null;
            }
            
            // Generate content ID
            String contentId = generateContentId(url, content);
            
            // Store content in blob storage
            String blobPath = blobStorageService.storeContent(contentId, content);
            
            // Create content entity
            Content contentEntity = new Content();
            contentEntity.setContentId(contentId);
            contentEntity.setUrl(url);
            contentEntity.setBlobPath(blobPath);
            contentEntity.setContentHash(DigestUtils.sha256Hex(content));
            contentEntity.setContentLength(content.length());
            contentEntity.setMetadata(metadata);
            contentEntity.setCreatedAt(LocalDateTime.now());
            
            // Save to database
            contentRepository.save(contentEntity);
            
            // Index in Elasticsearch
            elasticsearchService.indexContent(contentEntity);
            
            // Update duplicate detection
            duplicateDetectionService.addContent(content);
            
            log.info("Content stored successfully: {}", contentId);
            return contentId;
            
        } catch (Exception e) {
            log.error("Error storing content for URL: " + url, e);
            throw new ContentStorageException("Failed to store content", e);
        }
    }
    
    private String generateContentId(String url, String content) {
        String combined = url + "|" + DigestUtils.sha256Hex(content);
        return DigestUtils.sha256Hex(combined);
    }
}

@Entity
@Table(name = "content")
class Content {
    @Id
    private String contentId;
    
    @Column(nullable = false)
    private String url;
    
    @Column(name = "blob_path")
    private String blobPath;
    
    @Column(name = "content_hash")
    private String contentHash;
    
    @Column(name = "content_length")
    private Integer contentLength;
    
    @Column(name = "metadata", columnDefinition = "TEXT")
    private String metadataJson;
    
    @Column(name = "created_at")
    private LocalDateTime createdAt;
    
    // Getters and setters
    public void setMetadata(Map<String, Object> metadata) {
        try {
            ObjectMapper mapper = new ObjectMapper();
            this.metadataJson = mapper.writeValueAsString(metadata);
        } catch (Exception e) {
            this.metadataJson = "{}";
        }
    }
    
    public Map<String, Object> getMetadata() {
        try {
            ObjectMapper mapper = new ObjectMapper();
            return mapper.readValue(metadataJson, Map.class);
        } catch (Exception e) {
            return Collections.emptyMap();
        }
    }
}
```

## 📊 System Monitoring and Metrics

### Comprehensive Monitoring System
```java
@Component
public class CrawlerMetrics {
    
    private final MeterRegistry meterRegistry;
    
    public CrawlerMetrics(MeterRegistry meterRegistry) {
        this.meterRegistry = meterRegistry;
        
        // Gauge.builder takes the object to watch and the function that reads its value
        Gauge.builder("crawler.workers.active", this, CrawlerMetrics::getActiveWorkerCount)
            .description("Number of active crawler workers")
            .register(meterRegistry);
            
        Gauge.builder("crawler.queue.size", this, CrawlerMetrics::getQueueSize)
            .description("Number of URLs in queue")
            .register(meterRegistry);
    }
    
    public void recordUrlProcessed(String domain, boolean successful) {
        domainCounter("crawler.urls.processed", "Total URLs processed", domain).increment();
        
        if (successful) {
            domainCounter("crawler.urls.successful", "Successfully crawled URLs", domain).increment();
        } else {
            domainCounter("crawler.urls.failed", "Failed URL crawls", domain).increment();
        }
    }
    
    private Counter domainCounter(String name, String description, String domain) {
        // Tags are fixed when a meter is registered; the registry returns the
        // existing counter for a name and tag set that it has already seen
        return Counter.builder(name)
            .description(description)
            .tag("domain", domain)
            .register(meterRegistry);
    }
    
    public Timer.Sample startCrawlTimer() {
        return Timer.start(meterRegistry);
    }
    
    public void recordCrawlDuration(Timer.Sample sample, String domain) {
        sample.stop(Timer.builder("crawler.crawl.duration")
            .description("Time taken to crawl a URL")
            .tag("domain", domain)
            .register(meterRegistry));
    }
    
    private double getActiveWorkerCount() {
        // Implementation to get active worker count
        return 0; // Placeholder
    }
    
    private double getQueueSize() {
        // Implementation to get queue size
        return 0; // Placeholder
    }
}
```

## 🔧 Configuration and Deployment

### Application Configuration
```yaml
# application.yml
spring:
  application:
    name: web-crawler
  
  datasource:
    url: jdbc:postgresql://localhost:5432/crawler_db
    username: ${DB_USERNAME:crawler}
    password: ${DB_PASSWORD:password}
    hikari:
      maximum-pool-size: 20
      minimum-idle: 5
  
  jpa:
    hibernate:
      ddl-auto: validate
    properties:
      hibernate:
        dialect: org.hibernate.dialect.PostgreSQLDialect
        format_sql: true
  
  redis:
    host: ${REDIS_HOST:localhost}
    port: ${REDIS_PORT:6379}
    timeout: 2000ms
    lettuce:
      pool:
        max-active: 8
        max-wait: -1ms
        max-idle: 8
        min-idle: 0
  
  kafka:
    bootstrap-servers: ${KAFKA_BOOTSTRAP_SERVERS:localhost:9092}
    producer:
      key-serializer: org.apache.kafka.common.serialization.StringSerializer
      value-serializer: org.apache.kafka.common.serialization.StringSerializer
    consumer:
      group-id: crawler-group
      key-deserializer: org.apache.kafka.common.serialization.StringDeserializer
      value-deserializer: org.apache.kafka.common.serialization.StringDeserializer

crawler:
  workers:
    thread-pool-size: 10
    batch-size: 50
  politeness:
    default-delay-seconds: 1
    max-concurrent-per-domain: 2
  storage:
    blob-storage-path: /data/crawler/content
    max-content-size: 10485760  # 10MB, same limit as HttpClientService
  circuit-breaker:
    failure-rate-threshold: 50
    wait-duration-in-open-state: 30s
    sliding-window-size: 10

management:
  endpoints:
    web:
      exposure:
        include: health,info,metrics,prometheus
  endpoint:
    health:
      show-details: always
  metrics:
    export:
      prometheus:
        enabled: true
```

### Docker Configuration
```dockerfile
# Dockerfile
# The openjdk images are deprecated; Eclipse Temurin is a maintained OpenJDK build
FROM eclipse-temurin:17-jre

WORKDIR /app

COPY target/web-crawler-1.0.0.jar app.jar

# Install dependencies for PDF parsing
RUN apt-get update && apt-get install -y \
    fonts-liberation \
    libfreetype6 \
    && rm -rf /var/lib/apt/lists/*

EXPOSE 8080

ENTRYPOINT ["java", "-jar", "app.jar"]
```

### Docker Compose
```yaml
# docker-compose.yml
version: '3.8'

services:
  web-crawler:
    build: .
    ports:
      - "8080:8080"
    environment:
      - DB_USERNAME=crawler
      - DB_PASSWORD=password
      - REDIS_HOST=redis
      - KAFKA_BOOTSTRAP_SERVERS=kafka:9092
    depends_on:
      - postgresql
      - redis
      - kafka
    volumes:
      - ./data:/data/crawler
    restart: unless-stopped

  postgresql:
    image: postgres:13
    environment:
      POSTGRES_DB: crawler_db
      POSTGRES_USER: crawler
      POSTGRES_PASSWORD: password
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./sql/init.sql:/docker-entrypoint-initdb.d/init.sql
    ports:
      - "5432:5432"

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

  kafka:
    image: confluentinc/cp-kafka:latest
    environment:
      KAFKA_ZOOKEEPER_CONNECT: zookeeper:2181
      KAFKA_ADVERTISED_LISTENERS: PLAINTEXT://kafka:9092
      KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR: 1
    depends_on:
      - zookeeper
    ports:
      - "9092:9092"

  zookeeper:
    image: confluentinc/cp-zookeeper:latest
    environment:
      ZOOKEEPER_CLIENT_PORT: 2181
      ZOOKEEPER_TICK_TIME: 2000

  elasticsearch:
    image: docker.elastic.co/elasticsearch/elasticsearch:8.7.0
    environment:
      - discovery.type=single-node
      - xpack.security.enabled=false
    ports:
      - "9200:9200"
    volumes:
      - elasticsearch_data:/usr/share/elasticsearch/data

volumes:
  postgres_data:
  redis_data:
  elasticsearch_data:
```

## 📈 Performance Optimization

### System Performance Metrics
```mermaid
graph TB
    subgraph "Performance Monitoring"
        M1[Throughput: 1000 URLs/min]
        M2[Latency: 500ms avg]
        M3[Success Rate: 95%]
        M4[Memory Usage: 2GB]
        M5[CPU Usage: 60%]
        M6[Disk I/O: 100 MB/s]
    end
    
    subgraph "Bottleneck Analysis"
        B1[Network I/O]
        B2[Parsing CPU]
        B3[Database Writes]
        B4[Queue Processing]
    end
    
    subgraph "Optimization Strategies"
        O1[Connection Pooling]
        O2[Async Processing]
        O3[Batch Operations]
        O4[Caching]
        O5[Load Balancing]
    end
    
    M1 --> B1
    M2 --> B2
    M3 --> B3
    M4 --> B4
    
    B1 --> O1
    B2 --> O2
    B3 --> O3
    B4 --> O4
    
    style M1 fill:#e1f5fe
    style O1 fill:#e8f5e8
```

### Scaling Strategy
```mermaid
graph LR
    subgraph "Horizontal Scaling"
        LB[Load Balancer]
        W1[Worker Node 1]
        W2[Worker Node 2]
        W3[Worker Node N]
        
        LB --> W1
        LB --> W2
        LB --> W3
    end
    
    subgraph "Data Layer Scaling"
        DBM[(Master DB)]
        DBR1[(Replica 1)]
        DBR2[(Replica 2)]
        
        DBM --> DBR1
        DBM --> DBR2
    end
    
    subgraph "Cache Layer"
        RC1[(Redis Cluster 1)]
        RC2[(Redis Cluster 2)]
        RC3[(Redis Cluster 3)]
    end
    
    W1 --> DBM
    W1 --> RC1
    W2 --> DBR1
    W2 --> RC2
    W3 --> DBR2
    W3 --> RC3
    
    style LB fill:#ffcccc
    style DBM fill:#ccffcc
    style RC1 fill:#ffffcc
```

---

## 🎯 Key Implementation Highlights

### 1. **Scalability Features**
- **Distributed Architecture**: Multiple worker nodes with load balancing
- **Queue-based Processing**: Redis-backed priority queues
- **Horizontal Scaling**: Auto-scaling worker nodes based on queue size
- **Database Sharding**: Partition data by domain or URL hash

### 2. **Performance Optimizations**
- **Connection Pooling**: Reuse HTTP connections
- **Batch Processing**: Process URLs in batches
- **Async Operations**: Non-blocking I/O operations
- **Intelligent Caching**: Multi-level caching strategy

### 3. **Reliability & Fault Tolerance**
- **Circuit Breaker Pattern**: Prevent cascade failures
- **Retry Logic**: Exponential backoff for failed requests
- **Health Checks**: Monitor component health
- **Graceful Degradation**: Continue operation during partial failures

### 4. **Monitoring & Observability**
- **Comprehensive Metrics**: Throughput, latency, error rates
- **Distributed Tracing**: Track requests across services
- **Real-time Dashboards**: Grafana visualization
- **Alerting**: Proactive issue detection

## 🎯 Interview Questions & Answers

### Q: How should a crawler worker handle concurrency when fetching pages?
**Answer:** Use non-blocking I/O with bounded concurrency, because fetching is mostly waiting on the network rather than using CPU. An event loop or async HTTP client, or lightweight threads such as Java virtual threads, can keep hundreds or thousands of requests in flight per machine, where one OS thread per request would use far more memory. Set a global cap on requests in flight and a per-host cap (often one connection), reuse keep-alive connections, and set connect, read and total timeouts plus a maximum response size. Run CPU-heavy parsing on a separate pool so it does not stall the fetch loop.

### Q: Which fetch failures should a crawler retry, and how?
**Answer:** Retry transient failures, such as timeouts, connection resets, 5xx responses and 429 Too Many Requests, and do not retry most other 4xx responses. Use exponential backoff with jitter and a small attempt limit, and honour a Retry-After header when the server sends one. A 404 or 410 means the page is gone, so record that and stop; a 403 or repeated 429s from one host signal that the whole host should be slowed down, not only that URL. For long waits, put the URL back in the frontier with a later fetch time instead of holding a worker while it sleeps.

### Q: One circuit breaker for all fetches or one per host: which should a crawler use?
**Answer:** Use one circuit breaker per host or domain, because crawl failures are almost always specific to one site. A single global breaker trips when a handful of broken or slow sites push the overall failure rate past its threshold, and then it blocks fetches to every healthy host as well. With per-host breakers, a failing host is paused and retried later while the rest of the crawl continues. The cost is more state, so create breakers on demand for hosts with recent traffic and expire idle ones. A shared breaker still makes sense for shared dependencies such as the database or blob store.

### Q: How should the parser extract and normalize links?
**Answer:** Resolve each link against the page's base URL, normalize it to one canonical form and filter it before the URL-seen check. Normalization usually lowercases the scheme and host, removes default ports and the fragment (the part after the # sign), resolves dot segments in the path, and strips known session or tracking parameters, so one page is not queued under many spellings. Then drop schemes such as mailto and javascript, honour a meta robots nofollow, and record any canonical link the page declares. Choose the parser from the response's Content-Type and charset, and read binary types such as PDF as bytes, not text.

### Q: How should a crawler store fetched pages and their metadata?
**Answer:** Store compressed page bodies in object or blob storage and keep a small metadata record per URL in a database keyed by a hash of the URL. Packing many pages into large files, for example in the WARC archive format, avoids the overhead of billions of tiny objects. The metadata record holds the fetch time, status code, content hash, blob location, and the ETag and Last-Modified headers, so recrawls can send conditional requests and skip unchanged pages that return 304 Not Modified. Write the blob before the metadata that points to it, so a crash leaves an orphaned blob rather than a pointer to missing data.

### Q: How would you let a crawler resume after a worker crash without losing or repeating much work?
**Answer framework:**

1. **Lease URLs:** when a worker takes a URL, record a lease with an expiry instead of deleting the URL from the frontier; if the worker dies, the lease expires and another worker picks the URL up.
2. **Acknowledge last:** mark a URL done only after its content, metadata and extracted links are durably written, which gives at-least-once processing.
3. **Make writes idempotent:** key stored pages and status updates by URL hash, plus fetch time when you keep versions, so processing a URL twice overwrites rather than duplicates.
4. **Checkpoint in-memory state:** periodically save the URL-seen Bloom filter, per-host next-fetch times and queue offsets to durable storage, or rebuild them from the database or log on restart.
5. **Trade-off:** shorter leases and more frequent checkpoints mean less repeated work after a crash but add write load, so tune them to typical fetch times and failure rates.

---
[← Back to Part 1: Core Architecture](./web-crawler-design.md) | [← Back to Main Guide](./README.md)

**Related Topics:**
- [Microservices Architecture](./microservices.md) - Service decomposition patterns
- [Circuit Breaker Pattern](./circuit-breaker.md) - Fault tolerance mechanisms
- [Monitoring & Alerting](./monitoring-alerting.md) - System observability
- [Performance Metrics](./performance-metrics.md) - System performance analysis
