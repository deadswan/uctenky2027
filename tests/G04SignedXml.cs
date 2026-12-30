// Offline interoperability probe only. No input, external trust or installed keys.
using System;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Security.Cryptography.Xml;
using System.Text;
using System.Xml;

public sealed class G04SignedXml : SignedXml
{
    const string Soap = "http://schemas.xmlsoap.org/soap/envelope/";
    const string Wsu = "http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-utility-1.0.xsd";
    const string Wsse = "http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd";
    const string TokenType = "http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-x509-token-profile-1.0#X509v3";
    const string Base64 = "http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-soap-message-security-1.0#Base64Binary";

    private G04SignedXml(XmlDocument document) : base(document) { }

    // SignedXml does not resolve the namespace-qualified wsu:Id by default.
    public override XmlElement GetIdElement(XmlDocument document, string id)
    {
        var bodies = document.GetElementsByTagName("Body", Soap);
        if (bodies.Count != 1 || bodies[0].ParentNode != document.DocumentElement)
            throw new CryptographicException("Expected a single direct SOAP Body.");
        var body = (XmlElement)bodies[0];
        if (id != "body" || body.GetAttribute("Id", Wsu) != id)
            throw new CryptographicException("Unexpected SOAP reference.");
        return body;
    }

    private static CngKey NewSigningKey()
    {
        var options = new CngKeyCreationParameters {
            Provider = CngProvider.MicrosoftSoftwareKeyStorageProvider,
            KeyUsage = CngKeyUsages.Signing,
            ExportPolicy = CngExportPolicies.None
        };
        options.Parameters.Add(new CngProperty("Length", BitConverter.GetBytes(2048), CngPropertyOptions.None));
        return CngKey.Create(CngAlgorithm.Rsa, null, options);
    }

    private static string Sign(string payload, RSA key, X509Certificate2 certificate)
    {
        var doc = new XmlDocument { PreserveWhitespace = true, XmlResolver = null };
        doc.LoadXml("<s:Envelope xmlns:s='" + Soap + "' xmlns:wsu='" + Wsu +
            "' xmlns:wsse='" + Wsse + "' xmlns:e='http://fs.gov.cz/eet/schema/v4'>" +
            "<s:Header><wsse:Security><wsse:BinarySecurityToken wsu:Id='cert' ValueType='" +
            TokenType + "' EncodingType='" + Base64 + "'>" +
            Convert.ToBase64String(certificate.RawData) + "</wsse:BinarySecurityToken>" +
            "</wsse:Security></s:Header><s:Body wsu:Id='body'>" + payload + "</s:Body></s:Envelope>");

        var signed = new G04SignedXml(doc) { SigningKey = key };
        signed.SignedInfo.CanonicalizationMethod = XmlDsigExcC14NTransformUrl;
        signed.SignedInfo.SignatureMethod = XmlDsigRSASHA256Url;
        var reference = new Reference("#body") { DigestMethod = XmlDsigSHA256Url };
        reference.AddTransform(new XmlDsigExcC14NTransform());
        signed.AddReference(reference);
        var token = doc.CreateElement("wsse", "SecurityTokenReference", Wsse);
        var link = doc.CreateElement("wsse", "Reference", Wsse);
        link.SetAttribute("URI", "#cert");
        link.SetAttribute("ValueType", TokenType);
        token.AppendChild(link);
        signed.KeyInfo.AddClause(new KeyInfoNode(token));
        signed.ComputeSignature();
        doc.GetElementsByTagName("Security", Wsse)[0].AppendChild(doc.ImportNode(signed.GetXml(), true));
        return doc.OuterXml;
    }

    private static void Check(string payload, string subject, RSA signer, RSA other)
    {
        var name = new X500DistinguishedName("CN=" + subject);
        var request = new CertificateRequest(name, signer, HashAlgorithmName.SHA256, RSASignaturePadding.Pkcs1);
        var generator = X509SignatureGenerator.CreateForRSA(signer, RSASignaturePadding.Pkcs1);
        var now = DateTimeOffset.UtcNow;
        using (var cert = request.Create(name, generator, now.AddMinutes(-1), now.AddMinutes(5), Guid.NewGuid().ToByteArray()))
        using (var trusted = cert.GetRSAPublicKey())
        {
            string wire = Sign(payload, signer, cert);
            if (Encoding.UTF8.GetByteCount(wire) > 12000)
                throw new InvalidOperationException("Test envelope exceeds 12 kB.");
            var received = new XmlDocument { PreserveWhitespace = true, XmlResolver = null };
            received.LoadXml(wire);
            var signatures = received.GetElementsByTagName("Signature", XmlDsigNamespaceUrl);
            var verifier = new G04SignedXml(received);
            verifier.LoadXml((XmlElement)signatures[0]);
            if (signatures.Count != 1 || verifier.SignedInfo.References.Count != 1 ||
                ((Reference)verifier.SignedInfo.References[0]).Uri != "#body" ||
                !verifier.CheckSignature(trusted) || verifier.CheckSignature(other))
                throw new CryptographicException("Unexpected signature verification result.");
        }
    }

    public static string Run()
    {
        using (var first = NewSigningKey())
        using (var second = NewSigningKey())
        using (var register = new RSACng(first))
        using (var server = new RSACng(second))
        {
            if (!first.IsEphemeral || !second.IsEphemeral ||
                first.ExportPolicy != CngExportPolicies.None || second.ExportPolicy != CngExportPolicies.None)
                throw new CryptographicException("The probe requires ephemeral non-exportable keys.");
            string uuid = Guid.NewGuid().ToString();
            string time = "2027-07-12T10:00:00+02:00";
            Check("<e:Trzba><e:Hlavicka uuid_zpravy='" + uuid + "' dat_odesl='" + time +
                "' prvni_zaslani='true'/><e:Data eic_popl='CZ8551015704' id_jednotky='202'" +
                " id_pokl='HORKA-PG-01' porad_cis='1' dat_trzby='" + time +
                "' celk_trzba='2550.00'/></e:Trzba>", "CZ8551015704", register, server);
            Check("<e:Odpoved><e:Hlavicka uuid_zpravy='" + uuid + "' dat_prij='" + time +
                "'/><e:Potvrzeni pok='" + Guid.NewGuid().ToString() +
                "-ff' test='true'/></e:Odpoved>", "G04-TEST-ONLY", server, register);
            return "G04 OK: ephemeral CNG, SignedXml, SOAP request and response, different keys";
        }
    }
}
